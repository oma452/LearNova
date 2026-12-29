# Architecture

## Request lifecycle (lesson question)

```mermaid
sequenceDiagram
    participant S as Student
    participant API as FastAPI router
    participant C as ChatbotController
    participant G as LangGraph tutor
    participant R as Retrieval (MCP tool)
    participant DB as Postgres + pgvector
    S->>API: POST /api/v1/students/chatbot/chat (JWT)
    API->>C: process_chat_message
    C->>G: astream(state, thread_id=session_id)
    G->>G: classify (lesson_question / roadmap / irrelevant)
    G->>R: search(query, lesson_ids=enrolled only)
    R->>DB: dense (pgvector) + full-text (tsvector), RRF fusion
    DB-->>R: chunks with lesson_id, chunk_id, page
    R-->>G: ranked chunks
    G->>G: abstain if best score < threshold, else cited answer
    G-->>C: answer + sources + abstained
    C->>DB: chat_metrics row (pseudonymous user id)
    C-->>S: ChatResponse with sources
```

## Layers

```mermaid
flowchart TD
    A[src/Api/routers] --> B[src/Controllers]
    B --> C[src/Models/services]
    C --> D[src/Models/repositories]
    D --> E[(PostgreSQL + pgvector)]
    B --> F[LangGraph tutor]
    F --> G[MCP lesson retrieval]
    G --> E
    B --> H[(Redis sessions)]
    F --> I[(Postgres checkpointer)]
```

## LangGraph tutor

```mermaid
flowchart TD
    START --> CLS[RequestClassifierNode]
    CLS -->|lesson_question| QA[LessonQANode: retrieve, cite or abstain]
    CLS -->|roadmap| GATE[HumanApprovalGateNode: interrupt]
    CLS -->|irrelevant| IRR[IrrelevantHandlerNode]
    GATE -->|approved| RM[RoadmapGeneratorNode]
    GATE -->|denied| IRR
    QA --> QR[QualityReflectionNode]
    RM --> QR
    QR -->|enhance, max 2 revisions| ENH[EnhancementNode]
    ENH --> QR
    QR -->|format| OUT[OutputFormatterNode]
    IRR --> OUT
    OUT --> END
```

Roadmap approval interrupts before the gate node and resumes from the
persistent Postgres checkpointer keyed by `session_id`, so approve/deny
works across separate HTTP requests and restarts:
`POST /api/v1/students/chatbot/roadmap/{session_id}/approve|deny`.
Approval is the student confirming their own roadmap: chat sessions are
claimed by their owner in Redis, and only the owner (or an admin) can
chat into, refresh, approve or deny a session.

## Access control

Retrieval is limited to lessons of classrooms the student is enrolled in.
The allowlist of lesson ids is resolved from enrollment first and applied
as a bound-parameter filter in both the dense (pgvector) and full-text
(tsvector) queries, before ranking. The in-memory core in
`src/Chatbot/retrieval.py` applies the same rule and is covered by the
cross-classroom access-control test.

## Data model (core tables)

```mermaid
erDiagram
    ADMINS ||--o{ TEACHERS : manages
    ADMINS ||--o{ STUDENTS : manages
    SUBJECTS ||--o{ CLASSROOMS : has
    TEACHERS ||--o{ CLASSROOMS : teaches
    CLASSROOMS ||--o{ CLASSROOM_STUDENTS : enrols
    STUDENTS ||--o{ CLASSROOM_STUDENTS : joins
    TEACHERS ||--o{ LESSONS : uploads
    LESSONS ||--o{ LESSON_CHUNKS : chunked_into
    LESSON_CHUNKS ||--o{ LESSON_VECTORS : embedded_as
    PARENTS ||--o{ PARENT_STUDENT_LINKS : follows
    STUDENTS ||--o{ PARENT_STUDENT_LINKS : linked
```
