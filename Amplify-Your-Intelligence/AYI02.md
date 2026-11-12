# 2. Rapid Prototyping


Now that you have completed the envisioning **Whiteboard session** and identified key business opportunities, it is time to move from ideas to a working prototype. Explore how an intelligent solution can bring the envisioned scenario to life, validate its potential, and demonstrate how it could work in practice.

## What is Turnstile?

Every time an AI agent calls a model, it uses tokens, and tokens cost money. **Turnstile** is an AI gateway and observability console that sits between your agents and the models they call. It records every call, so you can see which agent used how many tokens, what it cost, and set limits before costs grow out of control.

In this session, you will:

- Deploy **Turnstile** with GitHub Copilot.
- Connect the Caldova Foundry agents so their calls pass through Turnstile.
- Use the Turnstile console to view usage and cost per agent, set a budget, and review alerts.

## Rapid Prototyping using GitHub Copilot

You will use GitHub Copilot to generate ARM or Bicep templates using the Future State Architecture created during from the previous Whiteboarding exercise.

- **ARM templates:** JSON-based Infrastructure-as-Code files used to define and deploy Azure resources.
- **Bicep templates:** Simplified, declarative Infrastructure-as-Code files used to define and deploy Azure resources with cleaner syntax.

In the previous Envisioning session, you defined the **Future State Architecture** for the solution. In this session, you will use that architecture as the starting point for rapid prototyping.

Rather than manually implementing each component, you will provide the architecture and implementation requirements to **GitHub Copilot** and work with it interactively to build the prototype.

As you progress, **Copilot** may ask questions, request confirmations, or suggest implementation options. Review these interactions and provide the appropriate responses so that the prototype stays aligned with the intended architecture.

You will first set up **GitHub Copilot** and then use it to begin implementing the **Fabric IQ, Foundry IQ, and Work IQ** components of the solution.

### Sign in to GitHub Copilot Chat


1. Click on the **Visual Studio Code** from the VM desktop.

   ![](../Sandbox-Environment-Guides/Images/amp14.png)

1. Click on **Continue with GitHub** to sign in to GitHub Copilot.

   ![](../Sandbox-Environment-Guides/Images/amp18.png)

1. On the **Sign in to GitHub** tab, enter the provided **GitHub username** **(1)** in the input field, and click on **Sign in with your identity provider** to continue **(2)**.

    - **Username:** <inject key="GitHub User Name" enableCopy="true"/>

     ![](../Sandbox-Environment-Guides/Images/amp19.png)

1. Click on **Continue** on the **Single sign-on to CloudLabs Organizations** page to proceed.

   ![](../Sandbox-Environment-Guides/Images/amp20.png)

1. Click on **Accept**.

   ![](../Sandbox-Environment-Guides/Images/amp21.png)

1. Select **Continue** to **Authorize Visual Studio Code**.

   ![](../Sandbox-Environment-Guides/Images/amp22.png)

1. Select **Authorize Visual Studio Code**.

   ![](../Sandbox-Environment-Guides/Images/amp23.png)

1. Select **Open**.

   ![](../Sandbox-Environment-Guides/Images/amp24.png)

1. Once the Visual Studio code opens, choose any desired theme **(1)** and then click **Get Started (2)**.

   ![](../Sandbox-Environment-Guides/Images/b1.png)

   ![](../Sandbox-Environment-Guides/Images/amp26.png)

   >**Note:** If you get any error pop up, please **Close.**

    ![](../Sandbox-Environment-Guides/Images/b2.png)  

    - **Close** the pop up.  

     >**Note**: Please follow the steps sequentially as indicated by the numbered brackets (e.g., (1), (2), …) and execute them in the specified order.

1. Select **File (1)** and then **Open Folder (2)**.

   ![](../Sandbox-Environment-Guides/Images/amp27.png)

1. Navigate to **`C:\`** path **(1)**, then select the **miq-project** folder **(2)** and then **Select folder (3)**.

   ![](../Sandbox-Environment-Guides/Images/b56.png)


1. From the **GitHub Copilot Chat**, select **Models (1)** and then select **Trust Workspace to enable models (2)**.

   ![](../Sandbox-Environment-Guides/Images/b6.png)

1. Select **Trust Folder and Continue**.

   ![](../Sandbox-Environment-Guides/Images/amp30.png)

1. Click **Auto (1)**, then **turn off (2)** the **Auto** toggle button.

   ![](../Amplify-Your-Intelligence/Images/u31.png)

1. Expand **Other Models**.

   ![](../Amplify-Your-Intelligence/Images/u32.png)

1. Select **Claude Fable 5.1 (1)**, then set the thinking effort to **High (2)** and the context to **1M (3)**.

   ![](../Amplify-Your-Intelligence/Images/15.png)

    >**Note:** If you're unable to select the **Models**, please wait for `2-3 minutes` then check and make sure you're signed in properly.

1. Click on **Default permission (1)** and then set it to **Allow all (2)**.

   ![](../Sandbox-Environment-Guides/Images/b8.png)

1. Select **Enable**.

   ![](../Sandbox-Environment-Guides/Images/amp33.png)

1. Select the approved **Caldova-Future-State-Architecture.png** image.

   ![](../Amplify-Your-Intelligence/Images/18.png)

---

## Turnstile 01 (Optional): Deploy Turnstile with GitHub Copilot

In this section, you will deploy **Turnstile**, an AI gateway and observability console. Turnstile sits between your agents and the models they call. It records every call, so you can see tokens, cost and usage per agent, and set budgets and alerts.

> **Note:** This section is **optional**. Your instructor provides a shared Turnstile instance. If you already have the Turnstile console URL and login, skip this section and continue with **Prepare the Caldova Sample Data**. [VERIFY with Satyansh and Lei]

1. Navigate to **GitHub Copilot Chat** in VS Code and start a **new chat**.

1. Copy the prompt below into the chat and send. [VERIFY: region and timing]

   ```
   Deploy Turnstile tag v1.4.1 from https://github.com/xuleihive/turnstile.git to my Azure subscription in a new resource group named turnstile-finops-workshop in westus2. If there is no App Service quota in that region, tell me and propose another region. First inspect the release deployment guide, check my permissions and regional quota, register the Microsoft.App resource provider if it is not registered, and run the read-only deployment plan. Do not deploy until I approve the what-if. If the deployment script cannot run on this Windows machine, tell me the exact error and propose a fix before changing anything. Never display or commit passwords, keys, tokens or credential-file contents. After deployment, verify API health, the frontend version, Function indexing, Owner login and the APIM policy. Ask me before changing any budget or other operational setting.
   ```

1. Review the plan that Copilot shows. When it asks for approval, confirm.

1. Wait for the deployment to complete. This step takes about `30-40` minutes, because API Management is the slowest resource to create. Click **Keep** to keep the files.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Deploy_01_Image.png)

   <!-- TODO IMAGE: Turnstile_Deploy_01_Image.png - Copilot deployment summary. Remove this note after adding the image. -->

1. Navigate to the Azure portal and open the resource group **turnstile-finops-workshop**. Verify that the resources were created, such as the API Management service, web apps and the Event Hub namespace.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Deploy_02_Image.png)

   <!-- TODO IMAGE: Turnstile_Deploy_02_Image.png - Azure portal, resource group turnstile-finops-workshop, resource list. Remove this note after adding the image. -->

---

## Prepare the Caldova Sample Data

The agents in this workshop answer from the **Caldova sample data**: three short files that tell the November launch story, with a **7% production shortfall (18,900 units)**, **Plant 3** as the binding constraint, and not enough internal recovery to close the gap.

The three files are provided in the **caldova-sample-data** folder inside **miq-project**:

- `01-plant-and-production.md`
- `02-product-and-demand.md`
- `03-suppliers-and-cmos.md`

>**Note:** [VERIFY with Prapti] If the **caldova-sample-data** folder is already in your **miq-project**, skip **Generate the data files with GitHub Copilot (Optional)** and continue with **Upload the Data to Blob Storage**.

### Generate the data files with GitHub Copilot (Optional)

1. Navigate to **GitHub Copilot Chat** in VS Code and start a **new chat**.

1. From the **GitHub Copilot Chat**, click on **+ (1)** and then select the approved Caldova's **Future-State-Architecture.png (2)**.

   ![](../Sandbox-Environment-Guides/Images/b89.png)

1. Confirm the **Future-State-Architecture.png (1)** is attached, paste the below prompt in the chat box and click **Send (2)**.

   ```
   Read the attached Caldova Pharmaceutical architecture for the November NextGen Pharma launch and generate sample data for the data sources shown in it: Plant Capacity & Commitments, Batch Schedules & Changeovers, Equipment & Fill-Finish Availability, Product & Inventory Data, Demand Forecasts, Supplier & CMO Capacity, Quality & CMO Evaluation Records, Launch & Competitive Products, and RFP Status.

   Save them in a new folder named caldova-sample-data in this project as three Markdown files, with Markdown tables and one section per table:
   - 01-plant-and-production.md: Plant Capacity & Commitments, Batch Schedules & Changeovers, Equipment & Fill-Finish Availability.
   - 02-product-and-demand.md: Product & Inventory Data, Demand Forecasts, Launch & Competitive Products.
   - 03-suppliers-and-cmos.md: Supplier & CMO Capacity, Quality & CMO Evaluation Records, RFP Status.

   Keep shared IDs, dates and production units consistent across all tables. Include required launch production, committed production, maximum plant capacity, equipment qualification windows, fill-finish availability and feasible internal schedule recovery.
   Generate data for the same November launch planning period across three plants, with a 7% network production shortfall (about 18,900 units), Plant 3 as the binding constraint, and insufficient internal recovery to fully close the gap. Document and validate the shortfall calculation using required launch production as the denominator. Include available capacity and qualification records for pre-qualified CMOs to support evaluating external manufacturing options. Label the data as fictional demo data.

   Do not use Fabric or deploy anything to Azure. At the end, show me the shortfall calculation and the contents of the folder.
   ```

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Data_00_Image.png)

1. Wait for Copilot to finish. Review the summary, then click **Keep** to save the created files.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Data_01_Image.png)

1. In the **Explorer**, verify that the **caldova-sample-data** folder contains the three files.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Data_02_Image.png)

   >**Note:** The numbers in files you generate may differ slightly from the provided files. The answers in this workshop use the provided files: a **18,900 unit (7.0%)** shortfall, **PLT-03**, and **11,500 units** left after internal recovery.

### Upload the Data to Blob Storage

1. Navigate to **GitHub Copilot Chat** in VS Code and start a **new chat**.

1. From the **GitHub Copilot Chat**, click on **+ (1)** and then select the approved Caldova's **Future-State-Architecture.png (2)**.

   ![](../Sandbox-Environment-Guides/Images/b89.png)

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

   ![](../Amplify-Your-Intelligence/Images/Turnstile_01_Image.png)

1. If Copilot asks you questions, answer them as follows:

   - If it finds only a **deleted** Foundry account, do **not** restore it. Choose **Create a new Foundry account + project**.
   - When it asks to approve the billable resources (storage account, **Azure AI Search** Basic and the two model deployments), choose **True** and click **Submit**.

     ![](../Amplify-Your-Intelligence/Images/Turnstile_Approve_Image.png)

   - For anything else, choose the recommended option.

   >**Note:** [VERIFY] This step takes about `20-25` minutes. The Azure AI Search service is billable.

1. Wait for the process to complete. Once completed, you will see a Summary with the storage container and the knowledge base name, similar to the example below, although the details may vary. Select **Keep** to keep the created files.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_02_Summary_Image.png)

---

## Create the Launch Planning Agent

In this section, you will create the first agent. It answers launch-planning questions from the three data files. It reads all three files for each question, so it uses the **stronger model** in the Turnstile exercises and consumes more tokens.

1. In the same **GitHub Copilot Chat** where the knowledge base was created, paste the below prompt and click **Send**.

   ```
   Create one Foundry agent named caldova-launch-planning-agent in my existing Foundry project, on the gpt-5.4-mini deployment, with the Caldova knowledge base created in the previous step attached through the knowledge-base MCP tool.
   Instructions for the agent: answer launch-planning questions from the documents only, show the calculations, units and planning period, cite the file used, and never invent figures. The key questions are the November shortfall (required versus committed production), the constrained plant, feasible internal recovery, and whether external CMO capacity is needed.
   Test once with: "What is the November production shortfall, which plant is the binding constraint, and is external CMO capacity needed?" Confirm the knowledge-base tool was called and the answer matches the data files.
   Do not delete or change anything else, never print any key or password, and do not create a separate verification script. Report the agent name, ID and endpoint.
   ```

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Agent_01_Image.png)

1. Wait for the process to complete. Copilot shows the agent name, ID, endpoint, the knowledge-base tool it attached and its test result. Select **Keep** to keep the created files.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Agent_02_Image.png)

1. In the **Azure portal**, open **Resource groups** and select **rg-caldova-iq**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Agent_03_Image.png)

1. In the resource list, select the Foundry project **caldova-iq-project**, and open it in the **Foundry portal**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Agent_04_Image.png)

1. In the **Foundry portal**, click **Build (1)**, then **Agents (2)**, and open **caldova-launch-planning-agent (3)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Agent_05_Image.png)

1. Under **Knowledge**, verify that the knowledge base **caldova-kb** is attached to the agent.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Agent_06_Image.png)

1. In the agent **Chat**, paste the question below **(1)** and click **Send (2)**.

   ```
   What is the November production shortfall, which plant is the binding constraint, and is external CMO capacity needed?
   ```

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Agent_07_Image.png)

1. Verify that the answer shows a shortfall of **18,900 units (7.0%)**, **PLT-03** as the binding plant, **11,500 units** still uncovered after internal recovery, and that external CMO capacity is needed, with the data files cited as sources.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Agent_08_Image.png)

   >**Note:** At this point the agent calls its model directly, so Turnstile cannot see these calls yet. You will route it through Turnstile later in this lab.

---

## Create the Supplier Terms Agent

In this section, you will create the second agent. It answers from a **single supplier terms PDF**. It reads only one short document, so it uses the **simple model** in the Turnstile exercises.

1. Navigate to **GitHub Copilot Chat** in VS Code and start a **new chat**. Attach the **three data files**, paste the below prompt and click **Send**. [VERIFY: not yet tested]

   ```
   Generate one short, text-based PDF named Supplier-Terms.pdf with Caldova's fictional supplier terms: payment terms, delivery and lead-time commitments, quality and change-control obligations, audit rights and termination. Label it fictional demo content and do not present it as a regulatory requirement. Use company, product, plant and CMO names and IDs from the attached data files.
   Reuse the deployment storage account and upload the PDF to a new Blob container named caldova-supplier-terms. Create an Azure AI Search-backed knowledge base over the PDF, reusing the existing Search and embedding resources. Verify the PDF is indexed and readable.
   Create one Foundry agent named caldova-supplier-terms-agent in my existing Foundry project, on the gpt-5.4-mini deployment, with that knowledge base attached through the knowledge-base MCP tool. Instructions for the agent: answer only from the supplier terms PDF, cite the document, and never invent terms.
   Test once with: "What are the payment terms and the lead-time commitments for our CMOs?" Confirm the knowledge-base tool was called and the answer cites the PDF.
   Do not delete or change anything else, never print any key or password, and do not create a separate verification script. Report the agent name, ID and endpoint.
   ```

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Supplier_01_Image.png)

1. Wait for the process to complete. Copilot shows the agent name, ID, endpoint, the supplier terms knowledge base and its test result. Select **Keep** to keep the created files.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Supplier_02_Image.png)

1. In the **Foundry portal**, click **Agents (1)** and open **caldova-supplier-terms-agent (2)**. Both agents are now listed.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Supplier_03_Image.png)

1. Verify that the knowledge base **caldova-supplier-terms-kb (1)** is attached under **Knowledge**. In the agent **Chat**, paste the question below **(2)** and click **Send (3)**.

   ```
   What are the payment terms and the lead-time commitments for our CMOs?
   ```

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Supplier_04_Image.png)

1. Verify that the answer gives the payment terms and lead-time commitments and cites the supplier terms PDF (`Supplier-Terms.pdf`) as its source.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Supplier_05_Image.png)

---

## Turnstile 02: Connect the Agents to Turnstile and Track Usage

By default, a Foundry agent calls its model directly, so Turnstile cannot see the call. In this section, you will connect both agents to the Turnstile gateway. Each agent gets its own Turnstile subscription, so its usage appears under its own name. You will give the **Launch Planning agent** the **stronger model** and the **Supplier Terms agent** the **simple model**, and then compare their token use in the Turnstile console.

>**Note:** [VERIFY with Satyansh and Lei] Your instructor provides a shared Turnstile instance. You will need the **Turnstile console URL**, your **Turnstile login**, and the name of the Turnstile resource group (**turnstile-finops-workshop**).

### Deploy the Stronger Model

The Launch Planning agent uses a **stronger model** because it reads three documents for each question. Your Foundry project starts with only **gpt-5.4-mini**, so deploy **gpt-6.1-sol** now.

1. In the **Foundry portal**, click **Home (1)**, then **Explore models (2)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Model_01_Image.png)

1. Search for `gpt 6.1` **(1)** and select **gpt-6.1-sol (2)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Model_02_Image.png)

1. Click the arrow next to **Deploy (1)**, then select **Custom settings (2)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Model_03_Image.png)

1. Keep the deployment name **gpt-6.1-sol** and the type **Global Standard**. Move **Tokens per Minute Rate Limit** to the maximum, `250000` **(1)**, and click **Deploy (2)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Model_04_Image.png)

   >**Note:** Turnstile reserves a large number of tokens for every call, so a low rate limit can block the calls. Use the maximum.

1. Open **Models** and wait until **gpt-6.1-sol** shows **Succeeded**.

### Register the models in Turnstile

Turnstile only routes models that are registered and published. You need two models: the simple model **gpt-5.4-mini** and the stronger model **gpt-6.1-sol** [VERIFY: confirm gpt-6.1-sol with Satyansh, and that this subscription can deploy it]. If your instructor has already published both in your Turnstile instance, skip to **Create the Turnstile subscriptions**.

1. In the **Foundry portal**, click **Home (1)**. Copy the **Azure OpenAI endpoint (3)** with its copy icon, and copy the **API key** shown on the same page. Keep both for the next steps. You do not need the **Project endpoint (2)** here.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Connect_01_Image.png)

   >**Note:** Do not share the API key or paste it in a chat. You will paste it only into the Turnstile console.

1. Open the **Turnstile console** and sign in. In the left menu, click **Model Management (1)**, then open the **Connection (2)** tab.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Connect_02_Image.png)

1. On the **Connection (1)** tab, click **Add Connection (2)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Connect_03_Image.png)

1. Select **OpenAI-compatible API (1)** as the connection type and the existing **APIM gateway (2)**. For the **API Base URL (3)**, paste the Azure OpenAI endpoint and make sure it ends with `/openai/v1`, then click **Add connection (4)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Connect_04_Image.png)

1. Verify that the new connection for your Foundry account (`foundry-caldova-<your deployment ID>.openai.azure.com/openai/v1`) appears in the list with **0 models** and the status **Pending - Add first model**. The status updates when you add the first model in the next step.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Connect_05_Image.png)

   >**Note:** The URL must end with `/openai/v1`. The **Microsoft Foundry** connection type drops this path and fails with a 404 error, so do not use it here.

1. Click the **Model (1)** tab, then **Add Model (2)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Register_01_Image.png)

1. Select your **connection (1)**, the one for your Foundry account. Enter `gpt-5.4-mini` as the **Upstream model ID (2)**, and under **Price source** click **Azure (3)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Register_02_Image.png)

1. In the **Model** list, select **5.4 mini · Azure OpenAI GPT5**. Do not select the **5.4 mini pp** option, which is the priority-processing price.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Register_03_Image.png)

1. Check that **Model (1)** shows **5.4 mini** and that the **Charged rate** table is filled in. Leave **Context window** empty. Paste the Foundry **API key** you copied earlier into **Provider API Key (2)**, then click **Publish model (3)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Register_04_Image.png)

1. Verify that **GPT 5.4 Mini** is published and **Enabled**, with its prices shown.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Register_05_Image.png)

1. Now register the stronger model. Click **Add Model**, select the same **connection (1)** and enter `gpt-6.1-sol` as the **Upstream model ID (2)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Register_06_Image.png)

   >**Note:** The **Provider API Key** field does not appear this time. It is requested only for the first model published on a connection.

1. Under **Price source**, click **Azure (1)**, select **6.1 sol Std (2)** in the **Model** list, and click **Custom rule (3)**. Do not select **6.1 sol Flex**, which is a different price tier.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Register_07_Image.png)

1. This model has two price tiers, so Turnstile needs the point where the long-context price starts. Enter `272000` as the **Short-context input limit (1)** and `1050000` as the **Context window (2)**, then click **Publish model (3)**. [VERIFY: 272000 is from a third-party price site; confirm against the official Azure price page]

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Register_08_Image.png)

1. Verify that **GPT 6.1 Sol** and **GPT 5.4 Mini** are both published and **Enabled**. The older **GPT 5 Mini** row, if you see it, belongs to another environment and you can ignore it.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_Register_09_Image.png)

### Create the Turnstile subscriptions

Create one subscription for each agent. Repeat the steps below twice:

- `foundry-agent-caldova-launch-planning-agent`
- `foundry-agent-caldova-supplier-terms-agent`

1. Navigate to the **Azure portal**, open the resource group **turnstile-finops-workshop**, and open the **API Management service** whose name starts with `apim-turnstile`.

1. In the left menu, click **Subscriptions (1)**, then **+ Add subscription (2)**. Enter the **Name** and **Display name**, set **Scope** to **API** and select **turnstile-llm**, then click **Create**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_09_Image.png)

   <!-- TODO IMAGE: Turnstile_09_Image.png - Azure portal APIM Subscriptions list with both new subscriptions (keys hidden). Remove this note after adding the image. -->

1. Open the **Turnstile console**, click **Subscription Management**, then **Sync APIM**. Verify that both subscriptions are listed as **Active**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_10_Image.png)

   <!-- TODO IMAGE: Turnstile_10_Image.png - Turnstile Subscription Management with both subscriptions Active. Remove this note after adding the image. -->

1. Open each subscription, click the **pencil** icon under **Subscription quota**, set **Monthly Token limit** and **Token-per-minute limit** to `1000000`, and click **Save quota**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_11_Image.png)

   <!-- TODO IMAGE: Turnstile_11_Image.png - Edit subscription quota form with 1000000. Remove this note after adding the image. -->

   >**Note:** Turnstile reserves tokens before each call. The default limit of 100,000 is lower than the reservation, so the first call would be blocked with `budget_request_bound_exceeds_balance`.

### Connect the Foundry project to the Turnstile gateway

Create one connection for each agent, because each connection uses one subscription key. Repeat the steps below twice: use the Launch Planning subscription key with **gpt-6.1-sol**, and the Supplier Terms subscription key with **gpt-5.4-mini**.

1. Navigate to the **Foundry portal**, click **Manage (1)**, then **Resource details (2)**, open the **Admin-connected models (3)** tab, and click **Add (4)**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_12_Image.png)

   <!-- TODO IMAGE: Turnstile_12_Image.png - Foundry Manage > Resource details > Admin-connected models > Add. Remove this note after adding the image. -->

1. For **Connection type**, select **Azure API Management**, click **Select**, choose the `apim-turnstile` service and the **turnstile-llm** model API, then click **Select** and **Next**.

1. On **Authentication**, select **API key** and enter:

   - **API key:** the **Primary key** of the agent's subscription. In the Azure portal, open the API Management service, **Subscriptions**, click the **...** menu on that row, select **Show/hide keys**, and copy the **Primary key**.
   - **API key header name:** `Ocp-Apim-Subscription-Key`
   - **API key header value:** `{api_key}`

   ![](../Amplify-Your-Intelligence/Images/Turnstile_13_Image.png)

   <!-- TODO IMAGE: Turnstile_13_Image.png - Foundry Authentication page with header name visible and key hidden. Remove this note after adding the image. -->

   >**Note:** Copy the header name exactly. A misspelled header name returns `An employee token or a subscription key is required`. Do not share or screenshot the key.

1. Click **Next**. On **Model configuration**, keep **Static model list**, click **+ Add model**, and enter the **Name** (the model name, for example `gpt-5.4-mini`), a **Display name**, and **Format** **OpenAI**. Click **Save**, then complete the wizard by clicking **Add**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_14_Image.png)

   <!-- TODO IMAGE: Turnstile_14_Image.png - Foundry model configuration (model name, OpenAI format). Remove this note after adding the image. -->

### Switch the agents to the Turnstile models

1. Click **Build**, then **Agents**, and open **caldova-launch-planning-agent**.

1. Open the **Model** dropdown and, under **Admin-connected**, select the **gpt-6.1-sol** that is routed through the Turnstile gateway. Do not select a plain model under **Deployments**, because it bypasses Turnstile. Keep the knowledge base attached.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_15_Image.png)

   <!-- TODO IMAGE: Turnstile_15_Image.png - agent Model dropdown with the Admin-connected model highlighted. Remove this note after adding the image. -->

1. Repeat for **caldova-supplier-terms-agent**, and select **gpt-5.4-mini** under **Admin-connected**.

1. In each agent **Chat**, send the test question again and verify that the answer is still correct.

   >**Note:** The Launch Planning agent can take about `1` minute to answer because it makes several model calls.

### Exercise 1: See your calls in Turnstile

1. In the **Turnstile console**, click **Request Trace**.

1. Look at the newest rows. Each row is one call. Click a row and check the **processing path** (it starts with the subscription name), the **model**, the **tokens** and the **latency**.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_16_Image.png)

   <!-- TODO IMAGE: Turnstile_16_Image.png - Request Trace with a selected row showing processing path and token breakdown. Remove this note after adding the image. -->

### Exercise 2: Compare the two agents

1. Open **Subscription Management**, open each agent subscription, and note **Total Tokens** and **Estimated cost** under **Usage this month**.

1. Click **Usage Breakdown** and look at the **Model** view.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_17_Image.png)

   <!-- TODO IMAGE: Turnstile_17_Image.png - Usage Breakdown showing token use by model for both agents. Remove this note after adding the image. -->

1. Answer: which agent used more tokens per question, and which cost more? The Launch Planning agent reads three files and uses a stronger model, so it should use more tokens and cost more. [VERIFY with real numbers]

### Exercise 3: Set a budget and see it block calls

1. In **Subscription Management**, open the subscription of the Launch Planning agent, click the **pencil** icon under **Subscription quota**, set **Monthly Token limit** to `400000` [VERIFY: the exact number], and click **Save quota**.

   >**Note:** Turnstile reserves tokens before each call, so the limit must be higher than the reservation (about `132,000` tokens). A call uses about `58,000` tokens, so the budget runs out after a few questions.

1. Send the question in the Foundry agent chat again and again until the limit is used up.

1. When the budget is used up, the call is blocked with the error `budget_request_bound_exceeds_balance`.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_18_Image.png)

   <!-- TODO IMAGE: Turnstile_18_Image.png - the budget error in the Foundry chat. Remove this note after adding the image. -->

1. In the **Turnstile console**, open **Request Trace** to see the blocked call.

   ![](../Amplify-Your-Intelligence/Images/Turnstile_19_Image.png)

   <!-- TODO IMAGE: Turnstile_19_Image.png - blocked row in Request Trace (status 429). Remove this note after adding the image. -->

1. Restore the **Monthly Token limit** to `1000000`.

### Congratulations! You have connected the Caldova agents to Turnstile and used it to track usage and set a budget.

Starting with the **Future State Architecture** from the Envisioning session, you used an intent-driven approach to progressively bring the solution to life across **Foundry IQ and connecting and evaluating using Turnstile**.

Instead of manually creating and configuring every component, you described what you wanted the solution to achieve, provided the relevant architecture and requirements, and worked interactively with the AI tools to build and validate the prototype.

Throughout the process, the tools could ask questions, request confirmation, identify issues, and help refine the implementation. This makes rapid **prototyping** an iterative conversation between your idea and the technology, rather than a sequence of purely manual configuration steps


### Congratulations! You have successfully completed the `Rapid Prototyping using GitHub Copilot` session and validated the Microsoft IQ solution across Foundry IQ` and evaluated the token consumption using Turnstile`.


   



