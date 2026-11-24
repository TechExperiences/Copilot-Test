# 2. Rapid Prototyping


Now that you have completed the envisioning **Whiteboard session** and identified key business opportunities, it is time to move from ideas to a working prototype. Explore how an intelligent solution can bring the envisioned scenario to life, validate its potential, and demonstrate how it could work in practice.

In the previous session, you explored how intelligent agents could address business challenges, interact with enterprise data, and support better decision-making. You also established the Future State Architecture that defines how these capabilities come together.

In this session, you will take the next step: turning that architecture into a working solution using **GitHub Copilot** and **Microsoft Foundry**.

As you begin building intelligent agents, however, there is another important consideration beyond their functionality.

How do you understand, monitor, and manage what happens when these agents start interacting with AI models?

Every interaction with a model consumes tokens, contributes to operational costs, and introduces usage that needs to be monitored. As multiple agents begin operating simultaneously, understanding which agent is consuming resources, how much each interaction costs, and whether usage is staying within defined limits becomes increasingly important.

This is where Turnstile comes into the picture.

## Introducing Turnstile: Bringing Visibility and Control to AI Consumption

Turnstile is an AI gateway and observability console that sits between your AI agents and the models they use. It provides a centralized way to monitor model interactions, track token consumption, understand costs, and manage usage through configurable budgets and limits.

Rather than treating AI consumption as something to review after the fact, Turnstile gives you visibility into these interactions as they happen.

Throughout this session, you will first build two business-focused agents in Microsoft Foundry and establish their ability to answer questions using enterprise knowledge. You will then connect these agents to Turnstile to understand how their model usage differs and how consumption can be monitored and controlled.

By the end of the exercise, you will have a working prototype that demonstrates not only how intelligent agents can solve business problems, but also how their AI consumption can be observed and managed.

## What you will accomplish ?

In this session, you will:

- Use GitHub Copilot to build two Caldova agents in Microsoft Foundry: a Launch Planning agent and a Supplier Terms agent.
- Ground both agents in their respective knowledge sources and validate their responses.
- Connect both agents to Turnstile, routing their model calls through the gateway.
- Explore model-level usage, token consumption, request traces, and estimated costs.
- Compare consumption across the two agents and understand how model selection influences usage.
- Configure budgets and demonstrate how Turnstile enforces consumption limits.

You will deploy your own Turnstile instance using GitHub Copilot. Every time an AI agent calls a model, it uses tokens, and tokens cost money. **Turnstile** is an AI gateway and observability console that sits between your agents and the models they call. It records every call, so you can see which agent used how many tokens, what it cost, and set limits before costs grow out of control.

## Rapid Prototyping using GitHub Copilot

In the previous Envisioning session, you defined the **Future State Architecture** for the solution. In this session, you will use that architecture as the starting point for rapid prototyping.

Rather than manually implementing each component, you will provide the architecture and implementation requirements to **GitHub Copilot** and work with it interactively to build the prototype.

As you progress, **Copilot** may ask questions, request confirmations, or suggest implementation options. Review these interactions and provide the appropriate responses so that the prototype stays aligned with the intended architecture.

You will first set up **GitHub Copilot** and then use it to build the Caldova agents in **Microsoft Foundry**.

### Sign in to GitHub Copilot Chat


1. Click on the **Visual Studio Code** from the VM desktop.

   ![](../FinOps/Images/amp14.png)

1. Click on **Continue with GitHub** to sign in to GitHub Copilot.

   ![](../FinOps/Images/amp18.png)

1. On the **Sign in to GitHub** tab, enter the provided **GitHub username** **(1)** in the input field, and click on **Sign in with your identity provider** to continue **(2)**.

    - **Username:** <inject key="GitHub User Name" enableCopy="true"/>

     ![](../FinOps/Images/amp19.png)

1. Click on **Continue** on the **Single sign-on to CloudLabs Organizations** page to proceed.

   ![](../FinOps/Images/amp20.png)

1. Click on **Accept**.

   ![](../FinOps/Images/amp21.png)

1. Select **Continue** to **Authorize Visual Studio Code**.

   ![](../FinOps/Images/amp22.png)

1. Select **Authorize Visual Studio Code**.

   ![](../FinOps/Images/amp23.png)

1. Select **Open**.

   ![](../FinOps/Images/amp24.png)

1. Once the Visual Studio code opens, choose any desired theme **(1)** and then click **Get Started (2)**.

   ![](../FinOps/Images/b1.png)

   ![](../FinOps/Images/amp26.png)

   >**Note:** If you get any error pop up, please **Close.**

    ![](../FinOps/Images/b2.png)  

    - **Close** the pop up.  

     >**Note**: Please follow the steps sequentially as indicated by the numbered brackets (e.g., (1), (2), …) and execute them in the specified order.

1. Select **File (1)** and then **Open Folder (2)**.

   ![](../FinOps/Images/amp27.png)

1. Navigate to **`C:\`** path **(1)**, then select the **miq-project** folder **(2)** and then **Select folder (3)**.

   ![](../FinOps/Images/b56.png)


1. From the **GitHub Copilot Chat**, select **Models (1)** and then select **Trust Workspace to enable models (2)**.

   ![](../FinOps/Images/b6.png)

1. Select **Trust Folder and Continue**.

   ![](../FinOps/Images/amp30.png)

1. Click **Auto (1)**, then **turn off (2)** the **Auto** toggle button.

   ![](../FinOps/Images/u31.png)

1. Expand **Other Models**.

   ![](../FinOps/Images/u32.png)

1. Select **Claude Fable 5.1 (1)**, then set the thinking effort to **High (2)** and the context to **1M (3)**.

   ![](../FinOps/Images/15.png)

    >**Note:** If you're unable to select the **Models**, please wait for `2-3 minutes` then check and make sure you're signed in properly.

1. Click on **Default permission (1)** and then set it to **Allow all (2)**.

   ![](../FinOps/Images/b8.png)

1. Select **Enable**.

   ![](../FinOps/Images/amp33.png)

1. Select the approved **Caldova-Future-State-Architecture.png** image.

   ![](../FinOps/Images/18.png)

---

## Turnstile: Deploy Turnstile with GitHub Copilot

In this section, you will deploy **Turnstile**, an AI gateway and observability console. Turnstile sits between your agents and the models they call. It records every call, so you can see tokens, cost and usage per agent, and set budgets and alerts.

1. Navigate to **GitHub Copilot Chat** in VS Code and start a **new chat**.

1. At the bottom of the chat panel, click the permissions selector (it may show **Allow all**) and select **Assisted permissions (1)**. This lets Copilot check the risk of each action before it runs.

   ![](../FinOps/Images/Turnstile_Deploy_07_Image.png)

1. Before you paste the prompt, replace the two placeholders in it: **`<region>`** with the Azure region to use, for example `westus2`, and **`<your lab user email>`** with the **lab user email** from your lab details. Then paste the prompt into the chat and send.

   >**Note:** Copilot may ask you to approve some commands or to **Keep** changes while it runs. Approve them so the deployment can continue.

   ```
   Deploy Turnstile tag v1.4.1 from https://github.com/xuleihive/turnstile.git to my Azure subscription in a new resource group named turnstile-finops-workshop in <region, for example westus2>. If that region has no App Service quota, pick the nearest supported region and tell me. Use my lab user email <your lab user email> for the APIM publisher and the initial Owner.

   Clone the repository into a new folder named turnstile inside C:\miq-project. Use resourcePrefix tsws followed by the last 4 digits of my lab user ID and the Developer APIM SKU. Generate the Owner password into the gitignored credentials file in that folder, never print it, and tell me only the file path.

   You are pre-approved to do all of the following without asking me:
   - Register the Microsoft.App resource provider if it is not registered.
   - Install any missing prerequisites (uv, the Bicep CLI) and run uv sync --frozen in the turnstile folder.
   - Fix the deployment scripts for Windows inside the cloned folder only: guard os.fchmod, relax the 0600 file-mode checks, resolve az and npm to their .cmd paths, and handle temp-folder cleanup. Commit these to a local-only branch named windows-deploy-fixes. Never push.
   - Retry on temporary Azure errors. If the APIM virtual network update fails with ServiceLocked, retry every 20 minutes for up to 2 hours.
   - Do not rerun the full deploy script in a way that removes the APIM virtual network injection. If a rerun would do that, patch the templates locally so the existing APIM is not rewritten, and require zero changes and zero deletes on APIM, its NSG and all subnets in the what-if before you deploy.

   Run the read-only plan and what-if first. Show me a short summary (resources, region, SKU, number of creates and deletes) and wait for me to type deploy. After I type deploy, do not stop or ask me anything else. Do not delete, recreate or re-SKU anything. Never display or commit passwords, keys, tokens or credential-file contents. When it finishes, verify API health, the frontend version, Function indexing, Owner login and the APIM policy, and then give me one summary that prints the full Turnstile console URL (https://...azurewebsites.net), the resource group and the credentials file path. Do not change any budget or other operational setting.
   ```

1. Review the summary that Copilot shows. It lists the resource group **turnstile-finops-workshop**, the region, the **Developer** API Management SKU, and the number of resources to create and delete. When it asks for approval, type `deploy` and send.

   >**Note:** Turnstile creates billable resources (API Management, PostgreSQL, App Service plans, Event Hubs and storage). Do not leave them running after the lab. Pause or delete the resource group only with your instructor's approval.

   >**Note:** On Windows, Copilot installs the missing tools and fixes the deployment scripts in the cloned `turnstile` folder by itself. This does not change anything outside that folder and is not pushed anywhere.

1. Wait for the deployment to complete. This step usually takes `40` minutes to `2` hours, because API Management is the slowest resource to create. If Azure reports a temporary **ServiceLocked** error, Copilot retries automatically, so do not stop or close the chat. Copilot's final summary reports that API health, the frontend, the Functions and the Owner login passed. Click **Keep** to keep the files.

   ![](../FinOps/Images/Turnstile_Deploy_01_Image.png)


1. Navigate to the Azure portal and open **Resource groups**. Select the resource group **turnstile-finops-workshop (1)**.

   ![](../FinOps/Images/Turnstile_Deploy_02_Image.png)

1. Verify that the resources were created, such as the **App Service (1)** and the **API Management service (2)**.

   ![](../FinOps/Images/Turnstile_Deploy_03_Image.png)

1. In the VS Code **Explorer**, open **turnstile**, then **.turnstile**, and open **owner.credentials.json (1)**. Copy the **Owner password** from it. The file is gitignored. Do not share it, screenshot it or commit it.

   ![](../FinOps/Images/Turnstile_Deploy_04_Image.png)

1. Open the Turnstile console URL that Copilot printed in its final summary (`https://api-tsws<...>.azurewebsites.net`). Enter your lab user email **(1)** and the Owner password **(2)**, and click **Sign in (3)**.

   ![](../FinOps/Images/Turnstile_Deploy_05_Image.png)

1. Verify that **Executive Overview (1)** opens. The **Turnstile console URL** and the **login** are used in **Connect the Agents to Turnstile and Track Usage**.

   ![](../FinOps/Images/Turnstile_Deploy_06_Image.png)

---

## Prepare the Caldova Sample Data

The agents in this workshop answer from the **Caldova sample data**: three short files that tell the launch story, with a **7% production shortfall (18,900 units)**, **Plant 3** as the binding constraint, and not enough internal recovery to close the gap.

The three files are provided in the **caldova-sample-data** folder inside **miq-project**:

- `01-plant-and-production.md`
- `02-product-and-demand.md`
- `03-suppliers-and-cmos.md`

> **To do:** Confirm that the **caldova-sample-data** folder is already placed in **miq-project** on the lab VM.

>**Note:** If the **caldova-sample-data** folder is already in your **miq-project**, skip **Generate the data files with GitHub Copilot (Optional)** and continue with **Upload the Data to Blob Storage**.

### Generate the data files with GitHub Copilot (Optional)

1. Navigate to **GitHub Copilot Chat** in VS Code and start a **new chat**.

1. From the **GitHub Copilot Chat**, click on **+ (1)** and then select the approved Caldova's **Future-State-Architecture.png (2)**.

   ![](../FinOps/Images/b89.png)

1. Confirm the **Future-State-Architecture.png (1)** is attached, paste the below prompt in the chat box and click **Send (2)**.

   ```
   Read the attached Caldova Pharmaceutical architecture for the NextGen Pharma launch and generate sample data for the data sources shown in it: Plant Capacity & Commitments, Batch Schedules & Changeovers, Equipment & Fill-Finish Availability, Product & Inventory Data, Demand Forecasts, Supplier & CMO Capacity, Quality & CMO Evaluation Records, Launch & Competitive Products, and RFP Status.

   Save them in a new folder named caldova-sample-data in this project as three Markdown files, with Markdown tables and one section per table:
   - 01-plant-and-production.md: Plant Capacity & Commitments, Batch Schedules & Changeovers, Equipment & Fill-Finish Availability.
   - 02-product-and-demand.md: Product & Inventory Data, Demand Forecasts, Launch & Competitive Products.
   - 03-suppliers-and-cmos.md: Supplier & CMO Capacity, Quality & CMO Evaluation Records, RFP Status.

   Keep shared IDs, dates and production units consistent across all tables. Include required launch production, committed production, maximum plant capacity, equipment qualification windows, fill-finish availability and feasible internal schedule recovery.
   Generate data for the same launch planning period across three plants, with a 7% network production shortfall (about 18,900 units), Plant 3 as the binding constraint, and insufficient internal recovery to fully close the gap. Document and validate the shortfall calculation using required launch production as the denominator. Include available capacity and qualification records for pre-qualified CMOs to support evaluating external manufacturing options. Label the data as fictional demo data.

   Do not use Fabric or deploy anything to Azure. At the end, show me the shortfall calculation and the contents of the folder.
   ```

   ![](../FinOps/Images/Turnstile_Data_00_Image.png)

1. Wait for Copilot to finish. Review the summary, then click **Keep** to save the created files.

   ![](../FinOps/Images/Turnstile_Data_01_Image.png)

1. In the **Explorer**, verify that the **caldova-sample-data** folder contains the three files.

   ![](../FinOps/Images/Turnstile_Data_02_Image.png)

   >**Note:** The numbers in files you generate may differ slightly from the provided files. The answers in this workshop use the provided files: a **18,900 unit (7.0%)** shortfall, **PLT-03**, and **11,500 units** left after internal recovery.

### Upload the Data to Blob Storage

1. Navigate to **GitHub Copilot Chat** in VS Code and start a **new chat**.

1. From the **GitHub Copilot Chat**, click on **+ (1)** and then select the approved Caldova's **Future-State-Architecture.png (2)**.

   ![](../FinOps/Images/b89.png)

1. Click on **+** again and select the three Caldova data files from the **caldova-sample-data** folder.

   >**Note:** Select all three files. You do not need `README.md`.

1. Confirm the **Future-State-Architecture.png (1)** and the **three data files (2)** are attached, paste the below prompt **(3)** and click **Send (4)**.

   ```
   Use the attached Caldova data files as the knowledge source for Microsoft Foundry. The attached architecture is for context only. Do not use Fabric.

   1. Use the existing Microsoft Foundry project for my lab user in this subscription. If none exists, create a new Foundry account and project in the existing resource group rg-caldova-iq, in a region where gpt-5.4-mini and text-embedding-3-small are available. Do not restore any deleted account. Tell me its name and endpoint.
   2. Reuse the deployment storage account, or create one in the existing resource group rg-caldova-iq if absent. Upload the three files to a Blob container named caldova-documents without replacing unrelated files.
   3. Create an Azure AI Search-backed knowledge base over those files, reusing existing Search and embedding resources if present. Deploy text-embedding-3-small and gpt-5.4-mini in the Foundry account if they are missing. Verify the files are indexed and readable.
   Do not create an agent yet. Do not delete or change anything else, never print any key or password, and do not create a separate verification script. Ask me before creating anything billable that is not needed for this.
   ```

   ![](../FinOps/Images/Turnstile_01_Image.png)

1. If Copilot asks you questions, answer them as follows:

   - If it finds only a **deleted** Foundry account, do **not** restore it. Choose **Create a new Foundry account + project**.
   - When it asks to approve the billable resources (storage account, **Azure AI Search** Basic and the two model deployments), choose **True** and click **Submit**.

     ![](../FinOps/Images/Turnstile_Approve_Image.png)

   - For anything else, choose the recommended option.

   >**Note:** This step takes about `20-25` minutes. The Azure AI Search service is billable.

1. Wait for the process to complete. Once completed, you will see a Summary with the storage container and the knowledge base name, similar to the example below, although the details may vary. Select **Keep** to keep the created files.

   ![](../FinOps/Images/Turnstile_02_Summary_Image.png)

---

## Create the Launch Planning Agent

In this section, you will create the first agent. It answers launch-planning questions from the three data files. It reads all three files for each question, so it uses the **stronger model** in the Turnstile exercises and consumes more tokens.

1. In the same **GitHub Copilot Chat** where the knowledge base was created, paste the below prompt and click **Send**.

   ```
   Create one Foundry agent named caldova-launch-planning-agent in my existing Foundry project, on the gpt-5.4-mini deployment, with the Caldova knowledge base created in the previous step attached through the knowledge-base MCP tool.
   Instructions for the agent: answer launch-planning questions from the documents only, show the calculations, units and planning period, cite the file used, and never invent figures. The key questions are the shortfall (required versus committed production), the constrained plant, feasible internal recovery, and whether external CMO capacity is needed.
   Test once with: "What is the production shortfall, which plant is the binding constraint, and is external CMO capacity needed?" Confirm the knowledge-base tool was called and the answer matches the data files.
   Do not delete or change anything else, never print any key or password, and do not create a separate verification script. Report the agent name, ID and endpoint.
   ```

   ![](../FinOps/Images/Turnstile_Agent_01_Image.png)

1. Wait for the process to complete. Copilot shows the agent name, ID, endpoint, the knowledge-base tool it attached and its test result. Select **Keep** to keep the created files.

   ![](../FinOps/Images/Turnstile_Agent_02_Image.png)

1. In the **Azure portal**, open **Resource groups** and select **rg-caldova-iq**.

   ![](../FinOps/Images/Turnstile_Agent_03_Image.png)

1. In the resource list, select the Foundry project **caldova-iq-project**, and open it in the **Foundry portal**.

   ![](../FinOps/Images/Turnstile_Agent_04_Image.png)

1. In the **Foundry portal**, click **Build (1)**, then **Agents (2)**, and open **caldova-launch-planning-agent (3)**.

   ![](../FinOps/Images/Turnstile_Agent_05_Image.png)

1. Under **Knowledge**, verify that the knowledge base **caldova-kb** is attached to the agent.

   ![](../FinOps/Images/Turnstile_Agent_06_Image.png)

1. In the agent **Chat**, paste the question below **(1)** and click **Send (2)**.

   ```
   What is the production shortfall, which plant is the binding constraint, and is external CMO capacity needed?
   ```

   ![](../FinOps/Images/Turnstile_Agent_07_Image.png)

1. Verify that the answer shows a shortfall of **18,900 units (7.0%)**, **PLT-03** as the binding plant, **11,500 units** still uncovered after internal recovery, and that external CMO capacity is needed, with the data files cited as sources.

   ![](../FinOps/Images/Turnstile_Agent_08_Image.png)

   >**Note:** At this point the agent calls its model directly, so Turnstile cannot see these calls yet. You will route it through Turnstile later in this lab.

---

## Create the Supplier Terms Agent

In this section, you will create the second agent. It answers from a **single supplier terms PDF**. It reads only one short document, so it uses the **simple model** in the Turnstile exercises.

1. Navigate to **GitHub Copilot Chat** in VS Code and start a **new chat**. Attach the **three data files**, paste the below prompt and click **Send**.

   ```
   Generate one short, text-based PDF named Supplier-Terms.pdf with Caldova's fictional supplier terms: payment terms, delivery and lead-time commitments, quality and change-control obligations, audit rights and termination. Label it fictional demo content and do not present it as a regulatory requirement. Use company, product, plant and CMO names and IDs from the attached data files.
   Reuse the deployment storage account and upload the PDF to a new Blob container named caldova-supplier-terms. Create an Azure AI Search-backed knowledge base over the PDF, reusing the existing Search and embedding resources. Verify the PDF is indexed and readable.
   Create one Foundry agent named caldova-supplier-terms-agent in my existing Foundry project, on the gpt-5.4-mini deployment, with that knowledge base attached through the knowledge-base MCP tool. Instructions for the agent: answer only from the supplier terms PDF, cite the document, and never invent terms.
   Test once with: "What are the payment terms and the lead-time commitments for our CMOs?" Confirm the knowledge-base tool was called and the answer cites the PDF.
   Do not delete or change anything else, never print any key or password, and do not create a separate verification script. Report the agent name, ID and endpoint.
   ```

   ![](../FinOps/Images/Turnstile_Supplier_01_Image.png)

1. Wait for the process to complete. Copilot shows the agent name, ID, endpoint, the supplier terms knowledge base and its test result. Select **Keep** to keep the created files.

   ![](../FinOps/Images/Turnstile_Supplier_02_Image.png)

1. In the **Foundry portal**, click **Agents (1)** and open **caldova-supplier-terms-agent (2)**. Both agents are now listed.

   ![](../FinOps/Images/Turnstile_Supplier_03_Image.png)

1. Verify that the knowledge base **caldova-supplier-terms-kb (1)** is attached under **Knowledge**. In the agent **Chat**, paste the question below **(2)** and click **Send (3)**.

   ```
   What are the payment terms and the lead-time commitments for our CMOs?
   ```

   ![](../FinOps/Images/Turnstile_Supplier_04_Image.png)

1. Verify that the answer gives the payment terms and lead-time commitments and cites the supplier terms PDF (`Supplier-Terms.pdf`) as its source.

   ![](../FinOps/Images/Turnstile_Supplier_05_Image.png)

---

## Connect the Agents to Turnstile and Track Usage

By default, a Foundry agent calls its model directly, so Turnstile cannot see the call. In this section, you will connect both agents to the Turnstile gateway. Each agent gets its own Turnstile subscription, so its usage appears under its own name. You will give the **Launch Planning agent** the **stronger model** and the **Supplier Terms agent** the **simple model**, and then compare their token use in the Turnstile console.

### Sign in to the Turnstile console

Use the Turnstile instance you deployed in the previous section. You need the **Turnstile console URL** that Copilot printed in its final summary, and your **Turnstile login**: your lab user email and the Owner password from `owner.credentials.json`.

1. Open **Microsoft Edge**, click **New tab**, and paste the **Turnstile console URL (1)** from Copilot's final summary. Press **Enter**.

1. On **Sign in to Turnstile**, enter the **Email address (2)**: your lab user email, and the **Password (3)**: the Owner password from `owner.credentials.json`, then click **Sign in (4)**.

   ![](../FinOps/Images/Turnstile_Signin_01_Image.png)

   >**Note:** The password appears as dots. Do not click the eye icon or share the password.

1. Verify that the **Executive Overview** page opens, with the menu on the left (**Budget Management**, **Usage Breakdown**, **Request Trace**, **Model Management**, **Subscription Management**).

   ![](../FinOps/Images/Turnstile_Signin_02_Image.png)

   >**Note:** The deployment resource group is named **turnstile-finops-workshop**. You need it later in the Azure portal.

### Deploy the Stronger Model

The Launch Planning agent uses a **stronger model** because it reads three documents for each question. Your Foundry project starts with only **gpt-5.4-mini**, so deploy **gpt-5.4** now.

1. In the **Foundry portal**, click **Home (1)**, then **Explore models (2)**.

   ![](../FinOps/Images/Turnstile_Model_01_Image.png)

1. Click **Catalog (1)**, type `gpt 5.4` in the search box, and select **gpt-5.4 (2)**. Do not select **gpt-5.4-mini**, **gpt-5.4-pro** or **gpt-5.4-nano**.

   ![](../FinOps/Images/Turnstile_Model_02_Image.png)

1. Click the arrow next to **Deploy (1)**, then select **Custom settings (2)**.

   ![](../FinOps/Images/Turnstile_Model_03_Image.png)

1. Keep the deployment name **gpt-5.4** and the type **Global Standard**. Move **Tokens per Minute Rate Limit** to the maximum, `250000` **(1)**, and click **Deploy**.

   ![](../FinOps/Images/Turnstile_Model_04_Image.png)

   >**Note:** The screenshot shows the settings of a model that is already deployed, so its title says **Update gpt-5.4 deployment**. Your form says **Deploy gpt-5.4**.

   >**Note:** Turnstile reserves a large number of tokens for every call, so a low rate limit can block the calls. Use the maximum.

1. Click **Models (1)** and wait until **gpt-5.4** shows **Succeeded**. Check that **gpt-5.4-mini** also shows **Succeeded**.

   ![](../FinOps/Images/Turnstile_Model_05_Image.png)

   >**Note:** We tested **gpt-6.1-sol** as the stronger model, but through the Turnstile gateway it does not support the knowledge-base tool the agent uses, so this guide uses **gpt-5.4**.

### Register the models in Turnstile

Turnstile only routes models that are registered and published. You need two models: the simple model **gpt-5.4-mini** and the stronger model **gpt-5.4**.

1. In the **Foundry portal**, click **Home (1)**. Copy the **Azure OpenAI endpoint (3)** with its copy icon, and copy the **API key** shown on the same page. Keep both for the next steps. You do not need the **Project endpoint (2)** here.

   ![](../FinOps/Images/Turnstile_Connect_01_Image.png)

   >**Note:** Do not share the API key or paste it in a chat. You will paste it only into the Turnstile console.

1. In the **Turnstile console**, in the left menu, click **Model Management (1)**, then open the **Connection (2)** tab.

   ![](../FinOps/Images/Turnstile_Connect_02_Image.png)

1. On the **Connection (1)** tab, click **Add Connection (2)**.

   ![](../FinOps/Images/Turnstile_Connect_03_Image.png)

1. Select **OpenAI-compatible API (1)** as the connection type and the existing **APIM gateway (2)**. For the **API Base URL (3)**, paste the Azure OpenAI endpoint and make sure it ends with `/openai/v1`, then click **Add connection (4)**.

   ![](../FinOps/Images/Turnstile_Connect_04_Image.png)

1. Verify that the new connection for your Foundry account (`foundry-caldova-<your deployment ID>.openai.azure.com/openai/v1`) appears in the list with **0 models** and the status **Pending - Add first model**. The status updates when you add the first model in the next step.

   ![](../FinOps/Images/Turnstile_Connect_05_Image.png)

   >**Note:** The URL must end with `/openai/v1`. The **Microsoft Foundry** connection type drops this path and fails with a 404 error, so do not use it here.

1. Click the **Model (1)** tab, then **Add Model (2)**.

   ![](../FinOps/Images/Turnstile_Register_01_Image.png)

1. Select your **connection (1)**, the one for your Foundry account. Enter `gpt-5.4-mini` as the **Upstream model ID (2)**, and under **Price source** click **Azure (3)**.

   ![](../FinOps/Images/Turnstile_Register_02_Image.png)

1. In the **Model** list, select **5.4 mini · Azure OpenAI GPT5**. Do not select the **5.4 mini pp** option, which is the priority-processing price.

   ![](../FinOps/Images/Turnstile_Register_03_Image.png)

1. Check that **Model (1)** shows **5.4 mini** and that the **Charged rate** table is filled in. Leave **Context window** empty. Paste the Foundry **API key** you copied earlier into **Provider API Key (2)**, then click **Publish model (3)**.

   ![](../FinOps/Images/Turnstile_Register_04_Image.png)

1. Verify that **GPT 5.4 Mini** is published and **Enabled**, with its prices shown.

   ![](../FinOps/Images/Turnstile_Register_05_Image.png)

1. Now register the stronger model. Click **Add Model**, select the same **connection (1)**, enter `gpt-5.4` as the **Upstream model ID (2)**, and under **Price source** click **Azure (3)**.

   ![](../FinOps/Images/Turnstile_Register_06_Image.png)

   >**Note:** The **Provider API Key** field does not appear this time. It is requested only for the first model published on a connection.

1. Open the **Model** list **(1)** and select **5.4 · Azure OpenAI GPT5 (2)**, the first entry. Do not select **5.4 pp**, **5.4 pro**, **5.4 mini** or **5.4 nano**.

   ![](../FinOps/Images/Turnstile_Register_07_Image.png)

1. Check that **Model (1)** shows **5.4**, that **Pricing mode (2)** shows **Global**, and that the **Charged rate** table is filled in. Leave **Context window** empty and click **Publish model (3)**.

   ![](../FinOps/Images/Turnstile_Register_08_Image.png)

1. Click **Model Management (1)**, open the **Model** tab, and verify that **GPT 5.4** and **GPT 5.4 Mini** are both published and **Enabled**. Other rows, such as **GPT 5 Mini** or **GPT 6.1 Sol**, are not used in this guide, and you can ignore them.

   ![](../FinOps/Images/Turnstile_Register_09_Image.png)

### Create the Turnstile subscriptions

Create one subscription for each agent. Repeat the steps below twice:

- `foundry-agent-caldova-launch-planning-agent`
- `foundry-agent-caldova-supplier-terms-agent`

1. In the **Turnstile console**, **Add subscription** is disabled in this environment. The message **Creation is not available in this environment** appears and **Create and generate key** stays grey, even when the form is filled in. Create the subscription in the Azure portal instead.

   ![](../FinOps/Images/Turnstile_Sub_01_Image.png)

1. In the **Azure portal**, open the resource group **turnstile-finops-workshop** and open the **API Management service** whose name starts with `apim-tsws`. Click **Subscriptions (1)** in the left menu, then **+ Add subscription (2)**.

   ![](../FinOps/Images/Turnstile_Sub_06_Image.png)

1. Enter the **Name (1)** and **Display name (2)**, set **Scope (3)** to **API**, select **turnstile-llm (4)** as the **API**, and click **Create (5)**.

   ![](../FinOps/Images/Turnstile_Sub_02_Image.png)

1. Verify that the new subscription **(1)** appears in the **Subscriptions** list with the scope **API: turnstile-llm**.

   ![](../FinOps/Images/Turnstile_Sub_03_Image.png)

1. Return to the **Turnstile console**, click **Subscription Management**, and click **Sync APIM (1)**. Verify that the new subscription **(2)** is listed as **Active**.

   ![](../FinOps/Images/Turnstile_Sub_04_Image.png)

1. Repeat the steps in the Azure portal and the sync in Turnstile for the second subscription, `foundry-agent-caldova-supplier-terms-agent`. Verify that both new subscriptions are listed as **Active**.

   ![](../FinOps/Images/Turnstile_Sub_05_Image.png)

1. Open **foundry-agent-caldova-launch-planning-agent**, click the **pencil** icon next to **Department**, set **Organization** to **Contoso Global** and **Department** to **Commerce**, and click **Save**. Leave **Assigned person** as **Unallocated**. Repeat for **foundry-agent-caldova-supplier-terms-agent** with **Contoso Global** and **Finance**.

   >**Note:** Turnstile shows usage per department, so this is how the two agents appear separately in the dashboards. Turnstile only counts calls made after you save.

1. In **Subscription Management**, click the subscription **foundry-agent-caldova-launch-planning-agent** to open it. Scroll down to **Subscription quota** and click the **pencil** icon.

   ![](../FinOps/Images/Turnstile_Quota_01_Image.png)

1. Set **Monthly Token limit** and **Token-per-minute limit** to `1000000` and click **Save quota**. Repeat for **foundry-agent-caldova-supplier-terms-agent**.

   ![](../FinOps/Images/Turnstile_Quota_02_Image.png)

   >**Note:** Turnstile reserves tokens before each call. The default limit of 100,000 is lower than the reservation, so the first call would be blocked with `budget_request_bound_exceeds_balance`.

### Connect the Foundry project to the Turnstile gateway

Create one connection for each agent, because each connection uses one subscription key. Do the steps below for **Launch Planning** first, then repeat them for **Supplier Terms**.

| | Launch Planning | Supplier Terms |
|---|---|---|
| **Connection name** | `turnstile-launch-planning` | `turnstile-supplier-terms` |
| **API key** | Primary key of the Launch Planning subscription | Primary key of the Supplier Terms subscription |
| **Model Name** | `gpt-5.4` | `gpt-5.4-mini` |
| **Display name** | `gpt-5.4 (Turnstile)` | `gpt-5.4-mini (Turnstile)` |

1. Navigate to the **Foundry portal**, click **Manage (1)**, then **Resource details (2)**, open the **Connections (3)** tab, and click **Add connection (4)**.

   ![](../FinOps/Images/Turnstile_Connect_06_Image.png)

1. Select **AI Gateway (1)** and click **Continue (2)**.

   ![](../FinOps/Images/Turnstile_Connect_07_Image.png)

1. Under **Connection type**, select **Other source** and click **Select**. Enter the **Connection name (1)** from the table and the **Base URL (2)** below, then click **Select (3)**.

   ```
   https://apim-turnstile-q3sivkg6rnluq.azure-api.net/turnstile/llm
   ```

   ![](../FinOps/Images/Turnstile_Connect_08_Image.png)

1. Leave **Pass the deployment name in the URL path** and **Pass an API version in the URL** unchecked, and click **Next (1)**.

   ![](../FinOps/Images/Turnstile_Connect_09_Image.png)

1. On **Authentication**, select **API key (1)** and enter:

   - **API key (2):** the **Primary key** of the agent's Turnstile subscription. Copy it from the **Subscriptions** list of the API Management service in the Azure portal (click **...** next to the subscription, then **Show/hide keys**).
   - **API key header name (3):** `Ocp-Apim-Subscription-Key`
   - **API key header value (4):** `{api_key}`

   Then click **Next (5)**.

   ![](../FinOps/Images/Turnstile_Connect_10_Image.png)

   >**Note:** Copy the header name exactly. A misspelled header name returns `An employee token or a subscription key is required`. Do not share or screenshot the key.

   > **To do (agent name header):** Turnstile's **Agent** filter is predefined and cannot show custom agents. Passing a custom header shows the agent name in the console instead. Confirm the header name (for example `x-agent-name`) and where it appears (likely **Request Trace**), then add a step here: click **Add header**, enter the header name and the agent name as the value, and add a screenshot. Delete this note after that.

1. On **Model configuration**, click **Configure model (1)**.

   ![](../FinOps/Images/Turnstile_Connect_11_Image.png)

1. Keep **Static model list** and click **Add model (1)**.

   ![](../FinOps/Images/Turnstile_Connect_12_Image.png)

1. Enter the **Name (1)** and **Display name (2)** from the table, keep **Format (3)** as **OpenAI**, leave **Version** empty, and click **Save (4)**.

   ![](../FinOps/Images/Turnstile_Connect_13_Image.png)

1. Click **Select**, then click **Connect** to finish. The connection appears in the **Connections** tab.

1. Repeat steps 1 to 9 for **Supplier Terms** with its own connection name, key, and model values from the table.

### Switch the agents to the Turnstile models

1. Click **Build**, then **Agents**, and open **caldova-launch-planning-agent**.

1. Open the **Model** dropdown and, under **Connections**, select **gpt-5.4 (Turnstile) (1)**. Do not select a plain model under **Deployments**, because it bypasses Turnstile. Keep the knowledge base attached.

   ![](../FinOps/Images/Turnstile_15_Image.png)

1. Repeat for **caldova-supplier-terms-agent**, and select **gpt-5.4-mini (Turnstile)** under **Connections**.

1. In each agent **Chat**, send its test question again and verify that the answer is still correct.

   - **Launch Planning agent:**

     ```
     What is the production shortfall, which plant is the binding constraint, and is external CMO capacity needed?
     ```

     The answer must still show a shortfall of **18,900 units (7.0%)**, **PLT-03** as the binding plant, and **11,500 units** uncovered after internal recovery.

   - **Supplier Terms agent:**

     ```
     What are the payment terms and the lead-time commitments for our CMOs?
     ```

     The answer must still give the payment terms and lead-time commitments and cite `Supplier-Terms.pdf`.

   >**Note:** The Launch Planning agent can take about `1` minute to answer because it makes several model calls.

### Exercise 1: See your calls in Turnstile

1. In the **Turnstile console**, click **Request Trace (1)**.

1. Click the newest row **(2)**. Each row is one call to a model.

1. In **Request details**, check the **processing path (3)**. It starts with the subscription name, which tells you which agent made the call, and continues to the provider and the Foundry endpoint. Also check the **model**, the **tokens** and the **latency**.

   ![](../FinOps/Images/Turnstile_16_Image.png)

   >**Note:** The buttons at the top (**Department**, **Agent**, **People**) filter the page, and the filter stays on when you open another page. Click **Reset** to clear it.

### Exercise 2: Compare the two agents

1. In **Subscription Management (1)**, open **foundry-agent-caldova-launch-planning-agent**. Check the **Department (2)** and note **Total Tokens** and **Estimated cost** under **Usage this month (3)**.

   >**Note:** If **Department** shows **Unallocated**, click the **pencil** icon next to it, set **Organization** to **Contoso Global** and **Department** to **Commerce**, and click **Save**. Leave **Assigned person** as **Unallocated**. Turnstile only counts calls made after you save, so ask the agent a new question afterwards.

   ![](../FinOps/Images/Turnstile_Exercise2_Launch_Image.png)

1. Do the same for **foundry-agent-caldova-supplier-terms-agent**. Set its **Department** to **Finance** if it shows **Unallocated**.

   ![](../FinOps/Images/Turnstile_Exercise2_Supplier_Image.png)

1. Click **Usage Breakdown (1)**, select **Department (2)**, and look at **Department model distribution (3)**. Commerce shows the Launch Planning agent on **GPT 5.4**, and Finance shows the Supplier Terms agent on **GPT 5.4 Mini**.

   ![](../FinOps/Images/Turnstile_17_Image.png)

   >**Note:** The **unattributed** and **AI Platform** bars come from earlier use of this Turnstile instance. You can ignore them.

1. Answer: which agent used more tokens, and which cost more? The Launch Planning agent reads three files and uses a stronger model, so it uses more tokens and costs more. In our test it used `44,416` tokens (about `$0.16`) and the Supplier Terms agent used `22,695` tokens (about `$0.02`). Your numbers will be different.

### Exercise 3: Set a budget and see it block calls

1. In **Subscription Management**, open **foundry-agent-caldova-launch-planning-agent** and click the **pencil** icon under **Subscription quota**. Set **Monthly Token limit** to `150000` **(1)** and click **Save quota (2)**.

   ![](../FinOps/Images/Turnstile_Budget_01_Image.png)

   >**Note:** Turnstile reserves tokens before each call (about `134,000` tokens). A call is blocked when the tokens already used this month plus the reservation are more than the limit. A limit of `150000` is only a little above the reservation, so the budget blocks a call after one or two questions.

1. Send this question in the Foundry agent chat. If the call is not blocked, send it again.

   ```
   What is the production shortfall, which plant is the binding constraint, and is external CMO capacity needed?
   ```

1. When the budget is used up, the call is blocked with the error `budget_request_bound_exceeds_balance`.

   ![](../FinOps/Images/Turnstile_18_Image.png)

1. In the **Turnstile console**, open **Request Trace** and click the top row **(1)**, which has the status `400`. **Request details** shows the reason. The `limit` is your budget, `confirmed` is what the subscription has already used, and `request_bound` is the reservation that did not fit.

   ![](../FinOps/Images/Turnstile_19_Image.png)

1. Restore the **Monthly Token limit** to `1000000` and click **Save quota**, so the agent works again. Send the question once more to check that it answers.
   
### Congratulations! You have successfully completed the **Rapid Prototyping using GitHub Copilot** session.

Starting with the **Future State Architecture** established during the Envisioning session, you have used an intent-driven approach to progressively bring the solution to life using **Microsoft Foundry and Turnstile**.

You built and validated two business-focused agents, connected them to their respective knowledge sources, and integrated them with **Turnstile** to gain visibility into model interactions, token consumption, and estimated costs.

Through request tracing, usage comparisons, and budget configuration, you explored how AI workloads can be monitored and managed while balancing model capabilities, performance, and cost.

Throughout this journey, you worked interactively with AI tools, providing business context and implementation requirements while allowing them to suggest options, identify issues, and refine the solution.

This demonstrates how **rapid prototyping** is more than simply building individual components. It is an iterative conversation between your business vision and technology, helping transform an envisioned architecture into a working solution.

**You have now taken the first step towards building intelligent, observable, and cost-conscious AI solutions that can deliver meaningful business value.**
