# 🔬 Deep Research Agent

A full-stack, multi-agent AI application that generates deeply researched literature reviews using **LangGraph**, **SQL Database**, and **4 Academic APIs**.

## 🏗️ System Architecture

```mermaid
graph TD
    A[React UI] -->|POST Request| B[Flask API]
    B -->|1. Check Clarity| C{Is Topic Vague?}
    C -->|Yes| D[Ask Clarification Questions]
    D --> A
    C -->|No| E[LangGraph State Machine]
    
    subgraph LangGraph Agent
        E --> F[Scope Node]
        F --> G[Research Node]
        G -->|Split Sub-topics| H[Dynamic Agent - 4 APIs]
        H --> I[Write Node]
        I --> J[Format Markdown]
    end
    
    J -->|Save| K[(SQLite Database)]
    K -->|Fetch| B
    B -->|GET Response| A