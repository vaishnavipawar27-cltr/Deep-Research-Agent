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
    