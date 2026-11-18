## Interactive Q&A and Knowledge Sharing 

### Q1. What business challenge did the lab solve, and why did it need more than one tool? 

Answer: Caldova, a pharma company, has six months to enter a new market. Its data, knowledge, decisions and workflows are spread across teams and systems, so no single tool could cover it. The lab follows one journey: Know, Decide, Act, Build, then Secure and govern at scale. 

### Q2. Why did we Whiteboard before building anything? 

Answer: To agree on the right problems first. The team listed Caldova's top five pain points (disconnected data and systems, manual processes and reporting, limited data visibility, limited cross-team coordination, generic insights without business context) and turned them into five priorities with success criteria. Building then targets those priorities instead of guesswork. 

### Q3. How did GitHub Copilot speed up prototyping, and who stays in charge? 

Answer: Copilot in VS Code generated the infrastructure templates (ARM/Bicep) from the future-state architecture, which replaces writing them by hand. In Topic 1 it also helped plan, work as a coding agent and raise a draft pull request. People still review the result, fix security issues and decide what gets merged. 

### Q4. What does the Supply Chain BI Agent draw on, and how do we know its answers are good? 

Answer: Three sources of context: live business data through Fabric IQ, company documents through Foundry IQ, and business context from SharePoint through Work IQ. Quality is checked with Foundry evaluation, which scores answers for accuracy, relevance, completeness and groundedness, so the team can improve the agent before relying on it. 

### Q5. Why are there two agents, and how do they work together? 

Answer: They do different jobs. The Foundry agent analyzes supply chain data and knowledge. The Market Launch Coordinator in Copilot Studio uses that analysis, works where people already are (Teams and Microsoft 365) and runs a workflow that checks responses by email. Analysis and action stay separate, and people approve decisions. 

### Q6. How do we keep agents secure, governed and affordable as they grow? 

Answer: Treat agents like any other company resource. Agent 365 shows every agent and its details, data, activity, permissions and security. Entra manages identity and access, Purview protects data, Foundry guardrails limit unsafe outputs, Defender watches for threats, and the Microsoft 365 admin center billing views show what agents cost. 
