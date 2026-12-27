# תרשים זרימה

```mermaid
flowchart TD
    S[תרחיש] --> G[auditor: היתכנות]
    G --> L[logistics]
    L --> B[תקציב פעילויות]
    B --> I[itinerary]
    I --> A{auditor}
    A -->|פסילה, עד 3 סבבים| R[סוכן הנסיעות מחזיר לאחראי]
    R --> L
    R --> I
    A -->|אושר, אפשרי| P[trip_plan feasible]
    A -->|אושר, חלופות| H[infeasible + שאלה לנועה]
    A -->|3 סבבים בלי אישור| X[עצירה ודיווח]
```
