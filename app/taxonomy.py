"""Initiative themes, Devin use cases, personas and discovery questions."""
import re

# kind: "business" = strategic business initiative, "engineering" = engineering / technology investment
THEMES = {
    "ai": dict(label="AI & generative AI adoption", kind="engineering",
               kw=r"artificial intelligence|generative ai|gen ?ai\b|\bai\b|machine learning|large language model|\bllms?\b|agentic|ai agents?|copilot|ai-powered|ai-driven|ai-enabled"),
    "cloud": dict(label="Cloud migration & infrastructure modernization", kind="engineering",
                  kw=r"\bcloud\b|hybrid cloud|data cent(er|re) (consolidation|exit|migration)|\baws\b|amazon web services|azure|google cloud|kubernetes|infrastructure moderni|containeri"),
    "legacy": dict(label="Legacy system & core platform modernization", kind="engineering",
                   kw=r"legacy (system|technolog|application|platform|infrastructure)|mainframe|\bcobol\b|moderniz|technical debt|tech debt|core (systems? moderni|platform moderni|banking (system|platform|moderni|conversion))|re-?platform|end[- ]of[- ]life (system|software)|replace (our |the )?(existing|legacy)"),
    "erp": dict(label="ERP & enterprise platform transformation", kind="engineering",
                kw=r"\berp\b|enterprise resource planning|\bsap\b|s/4 ?hana|oracle cloud|workday|salesforce|enterprise (system|platform)s? (implementation|upgrade|transformation)|finance transformation|system implementation"),
    "data": dict(label="Data & analytics platform", kind="engineering",
                 kw=r"data (platform|and analytics|& analytics|analytics|lake|warehouse|science|capabilities|-driven)|advanced analytics|snowflake|databricks|real-time data|first-party data|data governance"),
    "security": dict(label="Cybersecurity & resilience", kind="engineering",
                     kw=r"cyber ?security|cyber-?attack|information security|ransomware|vulnerabilit|security incident|data breach|zero trust|threat (detection|intelligence)"),
    "devex": dict(label="Software engineering productivity & automation", kind="engineering",
                  kw=r"software development|software engineer|developer productivity|engineering (talent|productivity|capabilit)|automation of|intelligent automation|robotic process automation|\brpa\b|devops|digital workforce|technology talent"),
    "digital": dict(label="Digital commerce & customer experience", kind="business",
                    kw=r"digital (channel|sales|experience|capabilit|platform|commerce|engagement|first|transformation)|e-?commerce|omni-?channel|mobile app|\bapp\b|online (sales|ordering)|loyalty (program|platform)|personaliz|customer experience|guest experience|member experience|self-service"),
    "cost": dict(label="Cost transformation & operational efficiency", kind="business",
                 kw=r"cost (savings|reduction|optimization|efficienc|transformation|discipline)|productivity (initiative|program|savings)|efficiency (program|initiative)|restructuring|simplif|streamlin|operating model|margin expansion|transformation program"),
    "supply": dict(label="Supply chain & logistics optimization", kind="business",
                   kw=r"supply chain|logistics|warehous|fulfil?lment|distribution (center|network)|inventory (management|optimization)|procurement|sourcing|network optimization|last-mile"),
    "products": dict(label="Connected products, IoT & software-defined offerings", kind="business",
                     kw=r"connected (product|device|equipment|vehicle|machine)|\biot\b|internet of things|precision (ag|agriculture|technology)|autonom|software-defined|telematics|embedded software|\bsaas\b|subscription (service|revenue)|recurring revenue|digital (solution|service)s? (for|to) customers"),
    "mna": dict(label="M&A integration, spin-off & separation", kind="business",
                kw=r"acquisition of|completed the acquisition|acquired (the|all)|integration of (the )?(acquired|acquisition)|acquisition integration|spin-?off|separation of|planned separation|divest|carve-?out|transition services agreement|merger"),
    "regulatory": dict(label="Regulatory compliance & risk management", kind="business",
                       kw=r"regulatory (requirement|change|compliance|scrutiny)|compliance (program|requirement|obligation)|\bhipaa\b|sarbanes|\bsox\b|basel|\bnerc\b|\bfda\b|\bgdpr\b|privacy law|consent order|regulatory reporting"),
    "energy": dict(label="Grid modernization & energy transition", kind="business",
                   kw=r"grid moderni|renewable|clean energy|smart meter|advanced metering|\bami\b|decarboni|net[- ]zero|carbon[- ]free|energy transition|electrification"),
}

INVEST_VERBS = r"\b(invest(ing|ed|ment)?|launch(ed|ing)?|implement(ed|ing)?|transform(ing|ation)?|moderniz(e|ed|ing|ation)|accelerat(e|ed|ing)|expand(ed|ing)?|deploy(ed|ing)?|migrat(e|ed|ing|ion)|build(ing)?|built|upgrad(e|ed|ing)|scal(e|ed|ing)|roll(ed|ing)? out|introduc(e|ed|ing)|develop(ed|ing)?|automat(e|ed|ing))\b"
BOILERPLATE = r"forward-looking|could adversely|may adversely|no assurance|cannot assure|we may not|failure to|could harm|could be harmed|could result in|could negatively|risks and uncertainties"

USE_CASES = {
    "legacy_mod": dict(
        name="Legacy code modernization",
        summary="Devin reads and documents legacy codebases (COBOL, PL/SQL, VB6, older Java/.NET), then migrates modules to modern languages and cloud-native services in parallel sessions, with tests proving parity.",
        tasks=["Convert COBOL/JCL batch jobs to Java or Python services with parity tests", "Decompose a monolith module into services behind an API", "Generate Devin Wiki documentation for undocumented legacy systems"],
        metric="Months of migration backlog compressed into weeks; cost per migrated module"),
    "cloud_migration": dict(
        name="Cloud migration & infrastructure-as-code",
        summary="Devin containerizes applications, writes Terraform/CloudFormation, updates CI/CD pipelines and fixes the long tail of breakages that stall data-center exits.",
        tasks=["Containerize and deploy 50+ internal apps to Kubernetes", "Translate infra scripts to Terraform modules", "Update service configs and pipelines for the target cloud"],
        metric="Apps migrated per month; data-center exit date"),
    "upgrades": dict(
        name="Framework upgrades & tech-debt burn-down",
        summary="Devin works through version upgrades (Java 8→21, .NET Framework→.NET 8, Python 3.x, Angular/React, Spring Boot) and dependency bumps across hundreds of repos, opening PRs that pass CI.",
        tasks=["Upgrade Spring Boot 2→3 across a service fleet", "Retire deprecated internal libraries", "Clear end-of-support runtime findings"],
        metric="Repos upgraded per sprint; engineering hours returned to roadmap"),
    "testing": dict(
        name="Automated test generation & QA coverage",
        summary="Devin writes unit, integration and end-to-end tests for under-tested code, raising coverage and de-risking modernization and release velocity.",
        tasks=["Raise unit-test coverage on a critical service from 30% to 80%", "Build regression suites before a migration", "Convert manual QA scripts into automated tests"],
        metric="Coverage delta; escaped defects; release frequency"),
    "security_fix": dict(
        name="Vulnerability remediation at scale",
        summary="Devin takes SAST/SCA/container-scan findings (Snyk, SonarQube, Veracode, GitHub Advanced Security) and ships tested fix PRs, shrinking security backlogs without diverting product teams.",
        tasks=["Auto-remediate critical/high CVEs across repos", "Fix SonarQube code-quality and security hotspots", "Patch vulnerable dependencies with test validation"],
        metric="Mean time to remediate; backlog of open findings"),
    "data_eng": dict(
        name="Data pipeline engineering & migration",
        summary="Devin rewrites ETL (Informatica, SSIS, stored procedures, Hadoop) into dbt/Spark on Snowflake or Databricks, validating outputs row-for-row, and builds new pipelines for analytics and AI.",
        tasks=["Migrate stored-procedure ETL to dbt models", "Port Hadoop/Hive jobs to Databricks", "Build data-quality checks and lineage docs"],
        metric="Pipelines migrated; warehouse cost; time-to-data"),
    "erp_integration": dict(
        name="ERP modernization & integration engineering",
        summary="Devin handles custom-code remediation for SAP S/4HANA or Oracle migrations, plus the integration layer (APIs, middleware, EDI) that ERP programs depend on.",
        tasks=["Remediate custom ABAP flagged by S/4HANA readiness checks", "Build and test integration APIs between ERP and downstream systems", "Migrate interfaces off legacy middleware"],
        metric="Custom objects remediated; program timeline risk"),
    "digital_velocity": dict(
        name="Digital product feature velocity",
        summary="Devin picks up well-scoped Jira/Linear tickets for web, mobile and e-commerce teams from Slack, delivering PRs in parallel so roadmaps ship faster without adding headcount.",
        tasks=["Clear the small-ticket backlog for the mobile app", "Build A/B test variants and feature flags", "Implement API endpoints for new customer features"],
        metric="Tickets closed per engineer; cycle time"),
    "ai_apps": dict(
        name="AI application & agent engineering",
        summary="Devin accelerates internal AI programs: building RAG services, LLM integrations, MCP connectors and evaluation harnesses, so AI initiatives move from pilot to production.",
        tasks=["Build a retrieval-augmented assistant over internal docs", "Integrate LLM features into existing apps", "Create evaluation and guardrail test suites"],
        metric="AI use cases in production; time from pilot to launch"),
    "compliance_docs": dict(
        name="Compliance-driven changes & code documentation",
        summary="Devin implements regulatory code changes (reporting, logging, data retention, access controls) and auto-generates system documentation with Devin Wiki to support audits.",
        tasks=["Implement audit logging across services", "Document data flows for regulators with Devin Wiki", "Apply data-retention and privacy changes across codebases"],
        metric="Audit findings closed; time to implement regulatory change"),
    "mna_integration": dict(
        name="M&A integration & separation engineering",
        summary="Devin handles the integration or separation work that follows deals: system cutovers, API bridges, data migration and codebase disentanglement for spin-offs and TSA exits.",
        tasks=["Separate shared codebases for a spin-off", "Build data migration scripts for acquired-company systems", "Replace TSA-dependent services"],
        metric="TSA exit date; integration synergies captured"),
    "embedded_iot": dict(
        name="Connected product & industrial software",
        summary="Devin supports connected-product and industrial software teams: telematics platforms, edge services, firmware test harnesses and customer-facing digital tools.",
        tasks=["Build simulation and test harnesses for embedded code", "Extend telematics/IoT data ingestion services", "Ship customer portal features for connected equipment"],
        metric="Release cadence of software-enabled products"),
    "dev_productivity": dict(
        name="Engineering-wide productivity (Devin + Windsurf)",
        summary="Roll out Windsurf for every developer and Devin as an autonomous teammate for backlog work, with Devin Review for PR review and Devin Wiki/Search for onboarding into large codebases.",
        tasks=["Onboard engineers faster with Devin Wiki on core repos", "Use Devin Review on every PR", "Delegate small tickets to Devin from Slack/Jira"],
        metric="PR throughput; onboarding time; developer satisfaction"),
}

THEME_TO_USE_CASES = {
    "ai": [("ai_apps", 1.0), ("data_eng", 0.4), ("dev_productivity", 0.5)],
    "cloud": [("cloud_migration", 1.0), ("upgrades", 0.5), ("testing", 0.3)],
    "legacy": [("legacy_mod", 1.0), ("testing", 0.5), ("upgrades", 0.6)],
    "erp": [("erp_integration", 1.0), ("testing", 0.3), ("data_eng", 0.3)],
    "data": [("data_eng", 1.0), ("ai_apps", 0.4)],
    "security": [("security_fix", 1.0), ("upgrades", 0.4), ("compliance_docs", 0.3)],
    "devex": [("dev_productivity", 1.0), ("testing", 0.4)],
    "digital": [("digital_velocity", 1.0), ("testing", 0.4), ("ai_apps", 0.3)],
    "cost": [("dev_productivity", 0.7), ("legacy_mod", 0.4), ("cloud_migration", 0.3)],
    "supply": [("erp_integration", 0.6), ("data_eng", 0.5), ("digital_velocity", 0.3)],
    "products": [("embedded_iot", 1.0), ("digital_velocity", 0.4), ("testing", 0.3)],
    "mna": [("mna_integration", 1.0), ("data_eng", 0.3), ("erp_integration", 0.3)],
    "regulatory": [("compliance_docs", 1.0), ("testing", 0.3), ("security_fix", 0.3)],
    "energy": [("embedded_iot", 0.5), ("data_eng", 0.5), ("legacy_mod", 0.4)],
}

JOB_TO_USE_CASES = {
    "legacy": "legacy_mod", "erp": "erp_integration", "qa": "testing", "security": "security_fix",
    "data": "data_eng", "cloud_devops": "cloud_migration", "java_net": "upgrades", "ai_ml": "ai_apps", "software": "dev_productivity",
}

INDUSTRY_PROFILE = [
    # (regex on industry, tech intensity 0-1, domain flavor, regulated)
    (r"bank|financial|fintech|wealth|insurance|brokerage", 0.9, "core banking/policy administration platforms, batch processing, and customer-facing digital channels", True),
    (r"health|pharma|medical", 0.8, "clinical, claims and quality systems under HIPAA/FDA/GxP controls, plus device and patient-facing software", True),
    (r"retail|restaurant", 0.75, "e-commerce, loyalty, store systems, pricing and supply-chain platforms", False),
    (r"it solutions|communications tech|technology", 0.9, "product engineering, customer platforms and service delivery tooling", False),
    (r"automation|machinery|industrial manufacturing", 0.65, "connected equipment, embedded/firmware, MES/PLM integrations and dealer/customer portals", False),
    (r"utilit", 0.6, "grid/outage management, customer information systems (CIS), AMI data and SCADA integrations", True),
    (r"logistics|distribution|workforce", 0.7, "transportation/warehouse management platforms, marketplaces and partner integrations", False),
    (r"consumer packaged|beverage|agricultur|food|chemical|packaging", 0.5, "SAP/ERP, supply-chain planning, plant systems and consumer-facing digital", False),
    (r"real estate|airline|safety", 0.6, "operational platforms, customer apps and integration-heavy back-office systems", False),
]


def industry_profile(industry):
    for rx, intensity, flavor, regulated in INDUSTRY_PROFILE:
        if re.search(rx, industry, re.I):
            return dict(intensity=intensity, flavor=flavor, regulated=regulated)
    return dict(intensity=0.6, flavor="internal platforms and customer-facing applications", regulated=False)


PERSONAS = {
    "cio": dict(role="Chief Information / Technology Officer", rx=r"chief (information|technology|digital( and| &)? (technology|information))|information (and|&) (product|technology) officer|chief digital|technology officer|\bcio\b|\bcto\b",
                angle="enterprise technology roadmap, modernization timelines and engineering capacity"),
    "cdao": dict(role="Chief Data / AI / Digital Officer", rx=r"chief (data|analytics|ai|artificial intelligence|digital)",
                 angle="moving AI and data programs from pilots to production"),
    "vpe": dict(role="SVP / VP Engineering or Platform Engineering", rx=None,
                angle="backlog, developer productivity and delivery predictability"),
    "ciso": dict(role="Chief Information Security Officer", rx=r"chief (information )?security|\bciso\b",
                 angle="vulnerability backlog, remediation SLAs and secure-by-default engineering"),
    "cfo": dict(role="Chief Financial Officer / Transformation Office", rx=r"chief financial|chief transformation",
                angle="cost-transformation targets and technology spend efficiency"),
}

THEME_QUESTIONS = {
    "ai": ["Which AI use cases are in production today versus stuck in pilot, and what is blocking the rest?",
           "How are engineering teams using AI coding tools today, and how do you measure the impact?",
           "Who owns AI governance, and what approval does an autonomous coding agent need?"],
    "cloud": ["What share of workloads is still on-prem, and what is the target date for the next data-center exit?",
              "Where do migrations stall: refactoring, testing, or infrastructure-as-code?",
              "How many applications are queued for re-platforming over the next 12 months?"],
    "legacy": ["Which legacy platforms (mainframe, COBOL, older Java/.NET) carry the most risk or cost today?",
               "How well documented are those systems, and how many engineers still understand them?",
               "What would it be worth to compress the modernization timeline by 50%?"],
    "erp": ["Where are you in the ERP / S/4HANA journey, and how much custom code must be remediated?",
            "How many integrations depend on the ERP program, and who builds and tests them?"],
    "data": ["Which data platform are you consolidating on, and how many legacy pipelines still have to move?",
             "How long does it take to deliver a new data product today, from request to production?"],
    "security": ["How large is the open vulnerability backlog, and what is your remediation SLA for critical findings?",
                 "Which scanners do you rely on, and how much developer time goes to fixing their findings?"],
    "devex": ["How many engineers do you have (employees and contractors), and how is capacity split across new work, maintenance and tech debt?",
              "What developer-productivity metrics does leadership track (DORA, cycle time, PR throughput)?"],
    "digital": ["What digital roadmap items are slipping because of engineering capacity?",
                "How much of the digital backlog is small, well-scoped tickets an AI engineer could take?"],
    "cost": ["What technology savings are built into the current cost-transformation targets?",
             "How much do you spend on outsourced/offshore development, and for what kinds of work?"],
    "supply": ["Which supply-chain systems are being modernized, and what integration work is involved?"],
    "products": ["How large are the software teams behind your connected products, and what limits their release cadence?"],
    "mna": ["What integration or separation work from recent deals is still open, and what are the TSA deadlines?"],
    "regulatory": ["Which upcoming regulatory changes require code changes, and how are those projects resourced?",
                   "What security and compliance reviews (VPC deployment, SOC 2, data residency) would a vendor like Cognition go through?"],
    "energy": ["Which grid-modernization or customer-system programs are in flight, and which legacy platforms do they replace?"],
}

QUALIFYING_QUESTIONS = [
    "What languages, repositories and source-control/CI platforms (GitHub, GitLab, Bitbucket, Azure DevOps) do your teams standardize on?",
    "What are the success criteria for a 4–6 week Devin pilot, and who signs off?",
    "How do you buy developer tools today: central platform engineering, business-unit budgets, or the CIO office?",
    "Which security and deployment requirements apply (SaaS vs. VPC, SSO/SCIM, audit logs, code retention)?",
]
