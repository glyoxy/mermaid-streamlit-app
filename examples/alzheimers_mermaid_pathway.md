# Alzheimer's Clinical Pathway

The following Mermaid diagram represents the clinical pathway for Alzheimer’s assessment,
diagnosis, treatment eligibility, infusion governance, and longitudinal care.

```mermaid
flowchart TD
    A[Patient or family notices concerns<br/>memory change, executive dysfunction,<br/>language change, behavioural change] --> B[General Practice / Primary Care]

    B --> C[Initial GP assessment]
    C --> C1[History from patient and informant]
    C --> C2[Cognitive screen<br/>eg GPCOG, MMSE, MoCA if appropriate]
    C --> C3[Medication review<br/>including anticholinergic burden]
    C --> C4[Assess sleep, mood, delirium risk,<br/>alcohol, hearing, function]
    C --> C5[Vascular and metabolic risk review]
    C --> C6[Initial investigations<br/>FBC, UEC, LFT, calcium, glucose or HbA1c,<br/>TSH, B12 or folate as indicated]

    C --> D{Alternative or reversible<br/>cause identified?}
    D -->|Yes| E[Treat / correct cause<br/>and review cognition]
    E --> F{Persistent concern?}
    F -->|No| G[Routine follow-up in primary care]
    F -->|Yes| H[Refer for specialist cognitive assessment]

    D -->|No| H[Refer for specialist cognitive assessment]

    H --> I[Specialist assessment<br/>geriatrics, neurology, psychiatry or memory clinic]
    I --> I1[Detailed cognitive and functional assessment]
    I --> I2[Informant history and staging]
    I --> I3[Review comorbidity and frailty]
    I --> I4[Structural imaging<br/>prefer MRI where suitable]
    I --> I5[Consider biomarker pathway<br/>CSF or amyloid PET per access and indication]

    I --> J{Likely Alzheimer’s disease<br/>or mixed neurodegenerative process?}
    J -->|No| K[Manage according to alternate diagnosis<br/>vascular, FTD, DLB, depression, other]
    J -->|Yes| L[Confirm stage and treatment goals]

    L --> M[Parallel brain health optimisation]
    M --> M1[Sleep optimisation]
    M --> M2[Vascular risk reduction]
    M --> M3[Exercise and physical function plan]
    M --> M4[Medication rationalisation]
    M --> M5[Manage diabetes, hypertension, lipids]
    M --> M6[Carer education and support]
    M --> M7[Advance care and safety planning]

    L --> N{Potential candidate for<br/>disease-modifying therapy?}
    N -->|No| O[Standard dementia care pathway<br/>symptomatic therapy if indicated<br/>longitudinal follow-up]
    N -->|Yes| P[Anti-amyloid eligibility work-up]

    P --> P1[Confirm early symptomatic disease<br/>MCI or mild dementia due to Alzheimer’s]
    P --> P2[Biomarker confirmation of amyloid pathology]
    P --> P3[Baseline MRI and ARIA risk review]
    P --> P4[APOE counselling / testing if used locally]
    P --> P5[Assess exclusion criteria<br/>bleeding risk, severe comorbidity,<br/>advanced disease, logistics]
    P --> P6[Shared decision-making and consent]

    P --> Q{Eligible and suitable<br/>for anti-amyloid therapy?}
    Q -->|No| O
    Q -->|Yes| R[Enrol in infusion governance pathway]

    R --> R1[Baseline observations and counselling]
    R --> R2[Infusion scheduling and protocol]
    R --> R3[MRI surveillance for ARIA]
    R --> R4[Adverse event monitoring and escalation]
    R --> R5[Functional and cognitive review]
    R --> R6[Coordination with GP and specialists]

    R --> S[Ongoing multidisciplinary review]

    O --> S
    K --> S
    G --> S

    S --> T[Longitudinal care]
    T --> T1[Monitor cognition, function and behaviour]
    T --> T2[Review treatment benefit and burden]
    T --> T3[Continue brain health optimisation]
    T --> T4[Support carers and service navigation]
    T --> T5[Reassess goals of care over time]

    U[Pathophysiological rationale<br/>Alzheimer’s may involve amyloid and tau accumulation<br/>plus impaired glymphatic clearance, vascular-fluid coupling<br/>and early cholinergic network degeneration] -. informs .-> B
    U -. informs .-> I
    U -. informs .-> M
    U -. informs .-> R
```
