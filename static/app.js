document.addEventListener('DOMContentLoaded', () => {

    const form = document.getElementById('research-form');
    const input = document.getElementById('topic-input');
    
    // Sections
    const searchSection = document.querySelector('.search-section');
    const loadingState = document.getElementById('loading-state');
    const resultsState = document.getElementById('results-state');
    const errorState = document.getElementById('error-state');

    // Results Elements
    const resScore = document.getElementById('res-score');
    const resLoops = document.getElementById('res-loops');
    const pdfBtn = document.getElementById('pdf-download-btn');
    const subQueriesList = document.getElementById('sub-queries-list');
    const reportContent = document.getElementById('report-content');

    // Actions
    const resetBtn = document.getElementById('reset-btn');
    const retryBtn = document.getElementById('retry-btn');

    // Simulated Loading Step progression (since backend is fully synchronous over HTTP right now)
    let loaderInterval;
    const steps = [
        { id: 'step-planner', time: 0, text: "Setting up Groq LLaMA-3 planner, generating sub-queries..." },
        { id: 'step-research', time: 5000, text: "Searching Web and ArXiv for deepest insights..." },
        { id: 'step-analyze', time: 15000, text: "Analyzing gathered documents and compiling data..." },
        { id: 'step-write', time: 25000, text: "Drafting the report and routing through AI reviewer..." },
        { id: 'step-pdf', time: 35000, text: "Polishing citations and generating the final PDF..." }
    ];

    function startLoaderAnimation() {
        let currentStepIdx = 0;
        
        const updateStep = () => {
            if (currentStepIdx >= steps.length) return;
            
            // clear active
            document.querySelectorAll('.step').forEach(el => el.classList.remove('active'));
            
            // set active
            const st = steps[currentStepIdx];
            document.getElementById(st.id).classList.add('active');
            document.getElementById('loading-desc').textContent = st.text;
            
            currentStepIdx++;
        };

        updateStep();
        
        loaderInterval = setInterval(() => {
            updateStep();
        }, 8000); // Progress roughly every 8 seconds
    }

    function stopLoaderAnimation() {
        clearInterval(loaderInterval);
    }

    function showState(stateElement) {
        [searchSection, loadingState, resultsState, errorState].forEach(el => {
            el.classList.add('hidden');
        });
        stateElement.classList.remove('hidden');
    }

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const topic = input.value.trim();
        if (!topic) return;

        // Show loading state
        showState(loadingState);
        startLoaderAnimation();
        
        try {
            const res = await fetch('/api/research', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ query: topic })
            });

            const responseData = await res.json();
            stopLoaderAnimation();

            if (res.ok && responseData.status === 'success') {
                const data = responseData.data;
                
                // Populate Results
                resScore.textContent = data.score;
                resLoops.textContent = data.iterations;
                
                if (data.pdf_url) {
                    pdfBtn.href = data.pdf_url;
                } else {
                    pdfBtn.style.display = 'none';
                }

                if (data.audio_path) {
                    document.getElementById('audio-player-container').classList.remove('hidden');
                    document.getElementById('audio-player').src = "/" + data.audio_path;
                } else {
                    document.getElementById('audio-player-container').classList.add('hidden');
                }

                // Sub queries
                subQueriesList.innerHTML = '';
                data.sub_queries.forEach(q => {
                    const span = document.createElement('span');
                    span.className = 'tag';
                    span.textContent = q;
                    subQueriesList.appendChild(span);
                });

                // Markdown Report Parse
                reportContent.innerHTML = marked.parse(data.report);

                // Show Results
                showState(resultsState);
                renderMindMap(topic, data.sub_queries);
            } else {
                throw new Error(responseData.message || "Failed to generate research report.");
            }

        } catch (err) {
            stopLoaderAnimation();
            document.getElementById('error-msg').textContent = err.message || "Network error. Make sure the server is running.";
            showState(errorState);
        }
    });

    const resetUI = () => {
        input.value = '';
        showState(searchSection);
    };

    resetBtn.addEventListener('click', resetUI);
    retryBtn.addEventListener('click', resetUI);

    function renderMindMap(topic, subQueries) {
        const container = document.getElementById('mind-map');
        const nodes = new vis.DataSet([{ id: 0, label: topic, shape: 'star', color: '#ff3b6b', font: {color: 'white'} }]);
        const edges = new vis.DataSet([]);
        
        let nodeId = 1;
        subQueries.forEach((sq) => {
            nodes.add({ id: nodeId, label: sq, shape: 'box', color: '#8b5cf6', font: {color: 'white'} });
            edges.add({ from: 0, to: nodeId, color: {color: '#8b5cf6'} });
            let currentSqId = nodeId;
            nodeId++;
            
            nodes.add({ id: nodeId, label: 'Sources', shape: 'dot', color: '#3b82f6', font: {color: 'white'} });
            edges.add({ from: currentSqId, to: nodeId, color: {color: '#3b82f6'}, length: 100 });
            nodeId++;
        });

        const networkData = { nodes: nodes, edges: edges };
        const options = {
            physics: { barnesHut: { gravitationalConstant: -2000, springLength: 150 } },
            interaction: { zoomView: false }
        };
        new vis.Network(container, networkData, options);
    }

});
