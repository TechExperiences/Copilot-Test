## 1. Envisioning Session Using Whiteboarding


### Whiteboarding

Whiteboarding helps technical and business teams align on business goals, current challenges, future-state architecture, and solution priorities. It turns ideas into a shared visual plan and establishes the foundation for the solution participants will build throughout the workshop.

## Caldova Scenario

Let’s consider Caldova Pharmaceutical’s accelerated NextGen Pharma product launch. Caldova needs to determine whether it can close a 7% production-capacity gap across three plants. Manufacturing data, GMP guidance, market information, and organizational context need to come together to support this decision.

You will start with whiteboarding to architect the future state of an intelligent solution:
- Assess manufacturing capacity and identify gaps across plants
- Understand the impact on the NextGen Pharma launch
- Evaluate external manufacturing options
- Coordinate decisions across teams
- Use GMP guidance and competitor information to inform decisions
- Accelerate business value with Microsoft Foundry and AI working together
- Plan how to track AI token usage and cost per agent by adding **Turnstile** as an external source of telemetry


### Outcome

By the end of the envisioning session, participants have a shared view of **Caldova's business challenge**, the **future-state architecture**, how AI usage and cost will be tracked, and the **solution priorities** that guide the rest of the hands-on workshop.

> **See what each agent uses and costs, and keep AI spend within budget.**

### What Changed

Whiteboarding is connected directly to Caldova's launch story and serves as the entry point to the rest of the workshop. This makes the whiteboard the beginning of one continuous journey rather than a separate activity.

### How to create a Whiteboard using an existing template URL

1. Open a new browser tab in the Microsoft Edge .

1. Right-click on the following Whiteboard template link, ["Whiteboard Template"](https://sandboxailabs1002-my.sharepoint.com/:wb:/g/personal/amplify_user_sandboxailabs1002_onmicrosoft_com/IQAEQjjkekDEQa0tBw05W6zoAQ_uZrImWD3m2z1WE6YwPMY?e=hD6D5f), then select **Copy link** and then paste it into the browser tab.

1. If prompted, sign in with your ODL user credentials.

1. Once you log in, a pop-up message to create the new Whiteboard. Read the message and click**Got it**.

   ![](../FinOps/Images/amp71.png)

1. Use the **Zoom out** option to view the Whiteboard template clearly.

   ![](../FinOps/Images/UI_FinOps_Whiteboard_IMG.png)

1. Please follow along as the **facilitator** guides you through the **Business** and **Technical** Envisioning session. During the session, you will identify key business challenges, define priorities, assess the current environment, and design a future-state solution architecture.

### Activities

1. Review the **Business Envisioning Notes** to understand the organization's goals, challenges, and desired outcomes.

1. Go to the **Technical Envisioning** section and:
   - Capture the **top five pain points**.
   - Define the **top priorities** and corresponding **success criteria**.

1. Complete the **Technical Discovery** by documenting:
   - Current-state architecture and
   - Systems

1. Design the **future state architecture** to illustrate how the proposed solution addresses business needs and technical requirements.

1. In the **Future State Architecture**, add **Turnstile** as an external source of telemetry. It sits between the agents and the models and records the tokens, cost and calls for each agent, so the team can track usage and set budgets.

1. Review the completed envisioning outputs and validate their alignment with the desired business outcomes.

### Top 5 Pain Points

1. No visibility into which agent uses which model
1. No view of tokens and cost for each agent
1. No budgets or limits to stop overruns
1. Unclear cost difference between a stronger and a smaller model
1. No way to trace an individual request

### Top Priorities and Success Criteria

| Top Priority | Success Criteria |
|---|---|
| Visibility of AI usage | Requests and tokens are visible for each agent and model |
| Cost for each agent | Cost is visible for each agent |
| Budget control | Budgets and limits stop overruns before they happen |
| Right model for the job | Cost is compared between a stronger and a smaller model |
| Traceability | Individual requests can be traced |

## Next plan for Future State Architecture 

1. Once the **Future State Architecture** has been defined during the Envisioning session, the next step is to bring the proposed solution to life as a working prototype.

**Traditional Approach:**

1. Traditionally, after completing the architecture and identifying the required solution components, the next step would be to manually translate the design into Azure resources and configurations. This typically involves:

   - Identifying all the resources required for the solution.
   - Determining the Resource Groups and services where they should be created.
   - Creating and configuring the resources individually.
   - Setting up the required data sources, connections, and dependencies.
   - Validating that the components work together as intended.

1. The traditional approach can be time-consuming and heavily dependent on specialized expertise, particularly when developing and implementing agent-driven capabilities. 

1. In the next exercise, we will introduce a **prototype-based** approach that demonstrates how **GitHub Copilot** can accelerate the same activities with minimal manual effort, helping teams improve productivity, reduce errors, and focus more on expressing the desired solution, validating the outcome, and refining the prototype rather than manually building each individual component.

### Now, click on **`Next >>`** from the lower right corner to move on to **`Rapid Prototyping`**.
