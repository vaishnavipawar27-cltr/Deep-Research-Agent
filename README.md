# 🔬 Deep Research Agent for Research Papers

An AI-powered Literature Review Agent built with **LangChain**, **Groq**, **Flask**, and **MongoDB**. 

This system takes a research topic, scopes it, deploys parallel sub-agents to search real papers from arXiv, synthesizes the findings, and writes a fully cited literature review. It features a full-stack web UI to run, view, and download the generated reports.

## 🏗️ Architecture

The system follows the 3-phase design of Open Deep Research: **Scope -> Research -> Write**.

```mermaid
graph TD
    %% Phase 1: Scope
    subgraph Phase 1: Scope
        A[User Topic Input] --> B{Topic Clear?}
        B -->|No| C[Ask up to 2 Clarifying Questions]
        B -->|Yes| D[Generate Research Brief]
        C --> D
    end

    %% Phase 2: Research
    subgraph Phase 2: Research
        D --> E[Research Supervisor]
        E -->|Delegates Sub-topics| F1[Sub-Agent 1]
        E -->|Delegates Sub-topics| F2[Sub-Agent 2]
        E -->|Delegates Sub-topics| F3[Sub-Agent 3]
        
        F1 -->|arXiv API| G1[Findings Cleanup 1]
        F2 -->|arXiv API| G2[Findings Cleanup 2]
        F3 -->|arXiv API| G3[Findings Cleanup 3]
        
        G1 --> H{Gaps Found?}
        G2 --> H
        G3 --> H
        
        H -->|Yes, Max 2 Rounds| E
        H -->|No, Enough| I[All Cleaned Findings]
    end

    %% Phase 3: Write
    subgraph Phase 3: Write
        I --> J[Report Writer]
        D --> J
        J --> K[Final Literature Review]
    end

    %% Storage & UI
    subgraph Database & UI
        K --> L[(MongoDB Database)]
        L --> M[Flask Web Server]
        M --> N[HTML/CSS/JS Dashboard]
        N -->|User reads & downloads| O[User]
    end
    ## 🎨 Frontend Tech Stack & Text Tags Used

To build a responsive, interactive, and modern User Interface without the overhead of heavy frameworks like React, we used a combination of native web technologies (HTML, CSS, JavaScript) served by the Flask backend.

Here is a breakdown of the specific text tags used and why:

### 1. HTML5 (Structure)
HTML (HyperText Markup Language) provides the skeleton of the application.
*   **`<div>` and `<section>`:** Used as containers to group elements and apply CSS layouts (like the cards and the modal popups).
*   **`<input type="text">`:** Used for the "Research Topic" input field and the Clarification questions, allowing users to type text.
*   **`<button>`:** Used for actions like "Start Research", "Stop Research", "Download", and "Delete".
*   **`<form>`:** Wraps the input fields so the browser knows how to handle submission.
*   **`<table>` (with `<thead>`, `<tbody>`, `<tr>`, `<th>`, `<td>`):** Used to display the saved research history in a structured, readable grid (Topic, Date, Actions).
*   **`<textarea>` (Hidden):** Used to store the raw Markdown text of the report. When the user clicks "Download", JavaScript reads from this hidden tag to generate the `.md` file.
*   **`<pre class="mermaid">`:** A special tag used to hold the system architecture code. The `<pre>` tag ensures the browser doesn't mess up the spaces and newlines before the Mermaid.js library renders it into an SVG graph.

### 2. CSS3 (Styling)
CSS (Cascading Style Sheets) is used to make the UI look professional and modern.
*   **Google Fonts:** Used `<link>` tags to import **'Inter'** (a clean sans-serif font for the UI) and **'Merriweather'** (a serif font for the final Literature Review, making it look like a real academic paper).
*   **Flexbox (`display: flex`):** Used extensively to align buttons, create horizontal card layouts, and center the modals.
*   **CSS Variables (`--primary`, `--bg`):** Used to maintain a consistent color palette (purple, slate, white) across the entire app.
*   **Media/Modals:** Used fixed positioning and `overflow-y: auto` to ensure the architecture graph scrolls smoothly if it is taller than the screen.

### 3. JavaScript (Interactivity)
Vanilla JS is used to make the webpage dynamic without reloading.
*   **`fetch()` API:** Used to send **JSON** requests to the Flask backend (e.g., starting research, stopping research, and polling for clarification questions). This fixes the "415 Unsupported Media Type" error.
*   **`setInterval()`:** Used to "poll" the backend every 3 seconds to check if the AI needs clarification or if the research is finished.
*   **DOM Manipulation (`document.getElementById`):** Used to show/hide the report dropdowns, open/close modals, and change the text of the "Start" button to "⏳ Researching...".
*   **`Blob()` and `URL.createObjectURL()`:** Used to package the raw Markdown text into a downloadable `.md` file when the user clicks the download button.

### 4. Jinja2 (Python Templating)
Jinja2 is the bridge between Flask (Python) and HTML. It uses specific text tags to inject dynamic data:
*   **`{{ ... }}` (Double Braces):** Used to print variables. For example, `{{ session.topic }}` prints the saved topic from MongoDB, and `{{ token_count }}` prints the total tokens.
*   **`{% for ... %}` (Percent Braces):** Used for loops. For example, `{% for session in sessions %}` loops through the MongoDB database to generate a new table row `<tr>` for every saved research report.
*   **`{{ session.report_html | safe }}`:** The `| safe` filter is used to tell Jinja2 to render the HTML tags from the Markdown report properly, rather than printing them as plain text.

### 5. Mermaid.js (Graph Rendering)
We use a specific `<script type="text/template">` tag to hold the architecture graph code. Mermaid.js reads this text and automatically converts it into a beautiful SVG diagram, allowing users to click "View Architecture" and see the system flow directly inside the browser.