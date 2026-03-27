# 🔬 Autonomous Research System

<div align="center">

![AI Powered](https://img.shields.io/badge/AI-Powered-blueviolet?style=for-the-badge)
![Live](https://img.shields.io/badge/Live-Demo-brightgreen?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-blue?style=for-the-badge)

**An autonomous, multi-agent AI system that investigates, compiles, reviews, and synthesizes publication-ready research reports on any topic.**

[🌐 Live Demo](https://autonomous-research-system.onrender.com/) · [📁 Repository](https://github.com/Yashshakya1/autonomous-research-system) · [🐛 Report Bug](https://github.com/Yashshakya1/autonomous-research-system/issues)

</div>

---

## 📸 Screenshots

<table>
  <tr>
    <td align="center">
      <b>🏠 Landing Page</b><br/>
      <img src="screenshots/landing.png" alt="Landing Page" width="450"/>
    </td>
    <td align="center">
      <b>⚙️ Agent Initialization</b><br/>
      <img src="screenshots/initializing.png" alt="Agent Initializing" width="450"/>
    </td>
  </tr>
  <tr>
    <td align="center">
      <b>✅ Research Complete + Download</b><br/>
      <img src="screenshots/complete.png" alt="Research Complete" width="450"/>
    </td>
    <td align="center">
      <b>🧠 Research Brain-Map</b><br/>
      <img src="screenshots/brainmap.png" alt="Brain Map" width="450"/>
    </td>
  </tr>
  <tr>
    <td colspan="2" align="center">
      <b>📋 Explored Angles & Executive Summary</b><br/>
      <img src="screenshots/summary.png" alt="Explored Angles & Summary" width="600"/>
    </td>
  </tr>
</table>

---

## ✨ Features

- 🤖 **Multi-Agent Architecture** — Multiple specialized AI agents work in parallel to research your topic
- 🔍 **Web & ArXiv Deep Search** — Agents search both the open web and academic paper repositories
- 🧠 **Research Brain-Map** — Interactive visual knowledge graph showing how sub-queries connect to the main topic
- 📋 **Explored Angles** — Automatically generates and answers multiple research sub-questions
- 📝 **Executive Summary** — AI-synthesized, publication-ready report with abstract and detailed analysis
- 📄 **PDF Export** — Download the complete research report as a formatted PDF
- 🎙️ **Audio Summary** — Listen to an audio version of the research report
- 🔄 **Review Loops** — Agents iteratively review and score the report for quality (e.g., 8/10 across iterations)

---

## 🚀 How It Works

The system runs through **5 autonomous stages**:

```
1. 🗺️  Planning Sub-Queries      →  Breaks your topic into targeted research questions
2. 🌐  Web & ArXiv Deep Search   →  Agents search the web and academic databases
3. 🔗  Synthesizing Information  →  Consolidates findings across all sources
4. ✍️  Drafting & Review Loops   →  Writes, reviews, and refines the report iteratively
5. 📄  Generating Final PDF      →  Exports a polished, publication-ready PDF report
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | React / Next.js |
| **AI Planner** | Groq LLaMA-3 |
| **Search** | Web Search API + ArXiv API |
| **Report Generation** | LLM-based synthesis + PDF generation |
| **Visualization** | Interactive graph / Brain-Map |
| **Hosting** | Render |

---

## 📦 Installation & Setup

### Prerequisites

- Node.js `v18+`
- npm or yarn
- API keys (see [Environment Variables](#environment-variables))

### Clone the Repository

```bash
git clone https://github.com/Yashshakya1/autonomous-research-system.git
cd autonomous-research-system
```

### Install Dependencies

```bash
npm install
# or
yarn install
```

### Configure Environment Variables

Create a `.env.local` file in the root directory:

```env
# Groq API Key (for LLaMA-3 planner)
GROQ_API_KEY=your_groq_api_key_here

# Add any other required API keys below
# SEARCH_API_KEY=your_search_api_key_here
```

> 💡 Get your Groq API key at [console.groq.com](https://console.groq.com)

### Run Development Server

```bash
npm run dev
# or
yarn dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

### Build for Production

```bash
npm run build
npm start
```

---

## 🎯 Usage

1. **Enter a research topic** in the search bar on the home page
   - Example: *"The Impact of Quantum Computing on Cryptography"*
   - Example: *"Large Language Models in Healthcare"*

2. **Click "Research"** — the system will initialize agents and begin the 5-stage pipeline

3. **Watch the progress** — each stage lights up as agents complete their work

4. **View your results:**
   - 🧠 Explore the interactive **Brain-Map** to see how sub-topics connect
   - 📋 Read through all **Explored Angles** with detailed answers
   - 📝 Review the **Executive Summary** and full report
   - 📄 **Download the PDF** for offline use
   - 🎙️ **Play the audio summary** for a quick overview

---

## 📂 Project Structure

```
autonomous-research-system/
├── app/                    # Next.js app directory
│   ├── page.tsx            # Landing page
│   ├── layout.tsx          # Root layout
│   └── api/                # API routes
│       └── research/       # Research pipeline endpoints
├── components/             # React components
│   ├── ResearchInput.tsx   # Topic input + search UI
│   ├── AgentProgress.tsx   # Stage progress tracker
│   ├── BrainMap.tsx        # Interactive knowledge graph
│   ├── ExploredAngles.tsx  # Sub-query results display
│   └── ExecutiveSummary.tsx
├── lib/                    # Core logic
│   ├── agents/             # Individual AI agent modules
│   ├── search.ts           # Web + ArXiv search integrations
│   └── pdfGenerator.ts     # PDF report generation
├── public/                 # Static assets
├── screenshots/            # README screenshots
└── .env.local.example      # Environment variable template
```

---

## 🌐 Live Demo

Try it out without any setup:

👉 **[https://autonomous-research-system.onrender.com/](https://autonomous-research-system.onrender.com/)**

---

## 🤝 Contributing

Contributions are welcome! Here's how to get started:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'Add amazing feature'`
4. Push to the branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

## 👤 Author

**Yash Shakya**

- GitHub: [@Yashshakya1](https://github.com/Yashshakya1)

---

<div align="center">
  <b>If you find this project useful, please consider giving it a ⭐ on GitHub!</b>
</div>
