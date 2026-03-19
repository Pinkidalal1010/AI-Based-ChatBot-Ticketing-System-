# College AI Chatbot Ticketing System — Diagrams

---

## 1. System Architecture

```mermaid
flowchart TB
    subgraph CLIENT["Client Layer - HTML + CSS + JS"]
        A1[login.html]
        A2[index.html Chat UI]
        A3[dashboard.html Admin]
        A4[my_tickets.html]
    end

    subgraph FLASK["Flask Backend Layer"]
        B1[Auth Routes\nLogin and Register]
        B2[Chat Route\napi-chat]
        B3[Ticket Route\napi-create-ticket]
        B4[Admin Route\nDashboard]
        B5[Update Route\napi-update-ticket]
    end

    subgraph NLP["NLP + AI Layer"]
        C1[NLTK Tokenizer\nStopword Removal]
        C2[Keyword Classifier\n12 Categories]
        C3[Groq API\nLlama3-8b]
        C4[Fallback\nNLP Solution]
    end

    subgraph DB["Database Layer"]
        D1[(MySQL\nusers table)]
        D2[(MySQL\ntickets table)]
    end

    CLIENT -->|HTTP Requests - fetch API| FLASK
    FLASK -->|NLP Processing| NLP
    FLASK -->|CRUD Operations| DB
    C1 --> C2
    C2 --> C3
    C3 -->|API Fails| C4

    style CLIENT fill:#0f172a,color:#e2e8f0,stroke:#3b82f6
    style FLASK  fill:#0f172a,color:#e2e8f0,stroke:#06b6d4
    style NLP    fill:#0f172a,color:#e2e8f0,stroke:#10b981
    style DB     fill:#0f172a,color:#e2e8f0,stroke:#f59e0b
```

---

## 2. Chatbot NLP Pipeline

```mermaid
flowchart LR
    A([Raw Student Message]) --> B[Lowercase\nConversion]
    B --> C[Punctuation\nRemoval]
    C --> D[NLTK\nTokenization]
    D --> E[Stopword\nRemoval]
    E --> F[Keyword\nExtraction]

    F --> G{Keyword\nMatch Found?}

    G -- Yes --> H[Score Each\nCategory]
    H --> I[Pick Highest\nScore Category]
    I --> J[Get Department\nPriority and Solution]

    G -- No Match --> K[General Category\nAdministration\nMedium Priority]

    J --> L{Groq API\nAvailable?}
    K --> L

    L -- Yes --> M[Groq Llama3\nEnhances Response\nFriendly Tone]
    L -- No  --> N[Return Raw\nNLP Solution]

    M --> O([Final AI Response\nSent to Student])
    N --> O

    style A fill:#1e3a5f,color:#93c5fd,stroke:#3b82f6
    style O fill:#052e16,color:#6ee7b7,stroke:#10b981
    style G fill:#1a2236,color:#fcd34d,stroke:#f59e0b
    style L fill:#1a2236,color:#fcd34d,stroke:#f59e0b
    style M fill:#0f172a,color:#6ee7b7,stroke:#10b981
    style N fill:#0f172a,color:#fca5a5,stroke:#ef4444
```

---

## 3. Ticketing Workflow

```mermaid
flowchart TD
    A([Student Logs In]) --> B[Opens Chat Interface]
    B --> C[Types Problem\nor Clicks Suggestion]
    C --> D[POST to api-chat]

    D --> E[NLP Classifies Issue]
    E --> F[Groq AI Generates Solution]
    F --> G[Response shown with\nCategory + Dept + Priority]

    G --> H{Did solution\nresolve issue?}

    H -- Yes --> I([Conversation Ends\nNo Ticket Created])

    H -- No --> J[POST to api-create-ticket]
    J --> K[NLP re-classifies Issue]
    K --> L[Generate Ticket ID\nTKT-YYMMDD-XXX]
    L --> M[(Save to MySQL\ntickets table)]

    M --> N[Ticket Card shown\nto Student]
    N --> O[Student views in\nmy_tickets.html]

    M --> P[Admin sees ticket\nin dashboard.html]
    P --> Q[Admin filters and\nsearches tickets]
    Q --> R[Admin updates status\nOpen to In Progress\nto Resolved to Closed]
    R --> S([Ticket Resolved])

    style A fill:#1e3a5f,color:#93c5fd,stroke:#3b82f6
    style I fill:#052e16,color:#6ee7b7,stroke:#10b981
    style S fill:#052e16,color:#6ee7b7,stroke:#10b981
    style J fill:#1a2236,color:#fcd34d,stroke:#f59e0b
    style M fill:#0f172a,color:#fcd34d,stroke:#f59e0b
    style H fill:#1a2236,color:#fcd34d,stroke:#f59e0b
```

---

## 4. Database Architecture

```mermaid
erDiagram
    USERS {
        int id PK
        string name
        string roll_number UK
        string email UK
        string mobile
        string department
        string year
        string username UK
        string password
        enum role
        timestamp created_at
    }

    TICKETS {
        int id PK
        string ticket_id UK
        int user_id FK
        string student_name
        string roll_number
        string email
        string mobile
        text issue_description
        text ai_solution
        string category
        string department
        enum priority
        enum status
        string keywords
        timestamp created_at
        timestamp updated_at
    }

    USERS ||--o{ TICKETS : "raises"
```

---

## 5. Microservice Architecture

```mermaid
flowchart TB
    subgraph UI["Presentation Service - HTML + CSS + JS"]
        U1[Chat UI]
        U2[Auth Pages]
        U3[Admin Dashboard]
        U4[My Tickets]
    end

    subgraph AUTH["Auth Service - Flask Sessions"]
        A1[Login Handler]
        A2[Register Handler]
        A3[SHA-256 Password Hash]
        A4[Session Manager]
    end

    subgraph CHAT["Chat Service - Flask api-chat"]
        C1[Message Receiver]
        C2[NLP Processor]
        C3[Category Router]
    end

    subgraph AI["AI Service - Groq API"]
        AI1[Llama3-8b-8192 Model]
        AI2[Fallback NLP Solution]
    end

    subgraph TICKET["Ticket Service - Flask api-ticket"]
        T1[Ticket Creator]
        T2[Ticket ID Generator]
        T3[Priority Predictor]
        T4[Status Updater]
    end

    subgraph DATA["Data Service - MySQL"]
        DB1[(users)]
        DB2[(tickets)]
    end

    UI -->|HTTP| AUTH
    UI -->|fetch API| CHAT
    UI -->|fetch API| TICKET
    AUTH --> DATA
    CHAT --> AI
    CHAT --> TICKET
    TICKET --> DATA

    style UI     fill:#0f172a,color:#93c5fd,stroke:#3b82f6
    style AUTH   fill:#0f172a,color:#fca5a5,stroke:#ef4444
    style CHAT   fill:#0f172a,color:#6ee7b7,stroke:#10b981
    style AI     fill:#0f172a,color:#fcd34d,stroke:#f59e0b
    style TICKET fill:#0f172a,color:#c4b5fd,stroke:#8b5cf6
    style DATA   fill:#0f172a,color:#67e8f9,stroke:#06b6d4
```
