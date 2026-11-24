# Microsoft Technical Workshop: Build and Govern AI Agents with FinOps

*Build agents. Connect them. Govern the spend.*

![](../FinOps/Images/FinOps_Workshop_Banner.png)

## Caldova Scenario

**Challenge:** Caldova Pharmaceutical needs to determine whether it can close a 7% production-capacity gap across three plants.

**Problem:** As Caldova uses AI agents to answer these questions, it needs to see and control how those agents use AI models, including usage, cost and budgets.

**Approach:** Build two agents on Microsoft Foundry and use Turnstile to track and control how they use AI models.

**Goal:** **See what each agent uses and costs, and keep AI spend within budget.**

## Workshop Outcomes

By the end of the workshop, you will understand how to:

1. **Build** agents on Microsoft Foundry with GitHub Copilot.
2. **Ground** agents in Caldova business data and documents.
3. **Connect** agents to an AI gateway so every model call is recorded.
4. **Track** tokens, cost and usage for each agent.
5. **Control** spend with budgets and limits.
6. **Compare and optimize** model choices by cost.

## Workshop Overview

**Workshop Purpose:** This workshop helps technical teams build AI agents on Microsoft Foundry and use Turnstile to understand and control how those agents use AI models, including usage, cost and budgets. 

In this workshop, we will use Caldova Pharmaceutical’s accelerated NextGen Pharma launch as our business scenario. Caldova needs to determine whether it can close a 7% production-capacity gap across three plants. We will build two agents to support that decision, and then use Turnstile to see how they use AI models, what that costs, and how to set limits.

You will experience how AI agents can help turn this business challenge into action through one connected journey:

**Know the business → Decide what to do → Connect and track → Govern and control spend**

### You will experience: Build Agents Faster with GitHub Copilot

**GitHub Copilot + Microsoft Foundry**

You will use GitHub Copilot to prepare the Caldova sample data and build two agents: a Launch Planning agent on a stronger model and a Supplier Terms agent on a smaller, lower-cost model.

### You will experience: Agents That Know Your Business

**Microsoft Foundry**

You will ground each agent in Caldova data files and verify that its answers come from the right source.

### You will experience: Connect Agents to Turnstile

**Turnstile + Microsoft Foundry**

You will register the models in Turnstile, create a subscription for each agent, connect your Foundry project, and switch the agents to call their models through Turnstile.

### You will experience: Track Usage and Control Spend

**Turnstile**

You will explore how to manage AI usage by reviewing:

- Tokens, cost and requests for each agent
- Usage breakdown by model
- Individual requests in Request Trace
- Budgets and limits that stop overruns before they happen
- Cost differences between a stronger and a smaller model


## Configure your Local Environment

This workshop runs from your lab virtual machine and can also be run from your own machine. Use this page to confirm that you have the licenses, applications, resources, permissions, and values you need before you start.

### Prerequisites

#### What the exercises cover

| Topic | Activities | Built / used with |
|---|---|---|
| Build agents faster | Prepare Visual Studio Code with GitHub Copilot, generate the Caldova sample data, and create the data files | Visual Studio Code, GitHub Copilot |
| Ground agents in business data | Upload the Caldova documents, build knowledge bases, and create the launch-planning and supplier-terms agents | Azure AI Foundry, Azure Blob Storage, Azure AI Search, gpt-5.4, gpt-5.4-mini, text-embedding-3-small |
| Connect agents to Turnstile | Deploy Turnstile, create a subscription for each agent, and route agent calls through the gateway | Turnstile, Azure API Management, Azure AI Foundry |
| Track usage and control spend | Review usage and cost by agent and model, set budgets, trace a request, and compare models | Turnstile console |

#### 1. Licenses

| License | Required? | Why |
|---|---|---|
| Azure subscription | Yes | Hosts the Foundry project, storage, search, and Turnstile resources. Provided in the lab environment. |
| GitHub Copilot | Yes | Generates the data files and deploys Turnstile from Visual Studio Code. Provided in the lab environment. |

> **Note**: Microsoft Fabric and Microsoft 365 licenses are not required for this workshop.

#### 2. Applications (local machine)

| Application | Version | Why |
|---|---|---|
| Visual Studio Code | Latest | Runs GitHub Copilot and the terminal |
| GitHub Copilot and GitHub Copilot Chat extensions | Latest | Generate data files and deploy Turnstile |
| Git | Latest | Clones the Turnstile repository |

> **Note**: In the lab virtual machine these applications are already installed.

#### 3. Resources and services required

| Resource | Name in this guide | Configuration notes |
|---|---|---|
| Resource group | `rg-caldova-iq` | Holds the Foundry project, storage, and search resources |
| Azure AI Foundry project | `caldova-iq-project` | Hosts the two agents |
| Models | `gpt-5.4`, `gpt-5.4-mini`, `text-embedding-3-small` | Deploy any that are missing |
| Azure Blob Storage | Container `caldova-documents` | Stores the Caldova documents |
| Azure AI Search | Knowledge bases `caldova-kb`, `caldova-supplier-terms-kb` | Ground the agents in your data |
| Turnstile | Resources starting with `turnstile-finops-workshop` | Deployed by you in the Rapid Prototyping exercise |

#### 4. Roles and permissions

| Where | Role | Why |
|---|---|---|
| Azure subscription | Owner | Deploy Turnstile and create resources |
| Turnstile console | Owner | Sign in and manage budgets and subscriptions |

> **Note**: No Microsoft Graph or Fabric API permissions are required.

#### 5. Values to have ready

| Value | Where you get it |
|---|---|
| Lab user email and password | Environment tab of this lab guide |
| Azure region for the deployment | Your choice (the guide asks for it) |
| Turnstile console URL | Printed at the end of the deployment |
| Turnstile Owner password | The `.turnstile` credentials file created by the deployment. Keep it private. |
| Subscription key for each agent | Azure portal, API Management, Subscriptions |

## Accessing your Sandbox Environment


1. Once you're ready to dive in, your virtual machine and guide  will be right at your fingertips within your web browser.

    >**Note**: If prompted, click **Accept** to Proceed.

     ![](../FinOps/Images/amp12.png)

1. On your Virtual machine, click on the **Azure Portal** icon.

   ![](../FinOps/Images/amp13.png)

1. You'll see the **Sign in to Microsoft Azure** tab. Enter your credentials: 

   - **Email/Username:** <inject key="AzureAdUserEmail"></inject>

     ![](../FinOps/Images/amp15.png)

1. Next, enter your password: 
 
   - **Password:** <inject key="AzureAdUserPassword"></inject>

     ![](../FinOps/Images/amp16.png)

1. If the **Stay signed in**,select **Yes**.

   ![](../FinOps/Images/amp17.png)

1. You will return to this portal in later steps. Keep the portal open and proceed with the next steps.


### Validate Resources in Azure

1. In the Azure portal, search for **Resource groups** and select it.

1. Open **`rg-caldova-iq`** and confirm the Foundry project, storage account, and search service are listed.

   > **Note**: If a resource is missing, you create it in the Rapid Prototyping exercise.

### Click **`Next >>`** continue to the **`Envisioning Session Using Whiteboarding`**.

