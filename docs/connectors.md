# Connect your accounts (optional)

You do not need this. Every skill works with an export, and an export is the quickest way to start. A connector only saves you the download: Claude reads the numbers from the platform itself.

Only connectors made by the platform are listed here. All of this was read on the platforms' own pages, or checked by us, on 23 December 2026. It changes fast, so check the links.

| Platform | Official connector? | Can it change things? | How hard is it? |
|-|-|-|-|
| [Meta Ads](#meta-ads) | Yes, open beta | **Yes, budgets included** | Easy: a web address and a sign in |
| [Google Analytics](#google-analytics-and-search-console) | Yes | No, it only reads | Medium: one setup in Google Cloud |
| [Search Console](#google-analytics-and-search-console) | Google runs one, but we found no Google page about it | No, it only reads | Medium: the same setup |
| [Google Ads](#google-ads) | Yes | Some things. Not budgets, bids or campaigns | Hard: ask someone technical |
| [LinkedIn Ads](#linkedin-ads) | **None found** | | Use an export |

## Three rules before you connect

1. **Read only, where you can.** Sign in with an account that can view and not edit, if you have one.
2. **Keep approval on.** In Claude, open [Connectors](https://claude.ai/customize/connectors), choose the connector, open **Permissions**, and set every tool that can change something to **Always ask**. Never pick "Always allow" for those. Do not use Research while such a tool is on, because Claude can use tools there without asking. ([Claude's steps](https://support.claude.com/en/articles/13345190-get-started-with-claude-cowork), [Claude's advice on custom connectors](https://support.claude.com/en/articles/11175166-get-started-with-custom-connectors-using-remote-mcp))
3. **A person approves every budget change.** Better still, make it yourself in the ad platform. These skills only advise.

Whatever the connector reads goes to Claude, so check that your company allows it.

**How to add one in the Claude app:** open [Connectors](https://claude.ai/customize/connectors), click **Add**, then **Add custom connector**, and paste the address. The free plan allows one custom connector. On Team and Enterprise, an owner adds it first, in Organization settings.

**In Claude Code:** if you sign in with the same Claude account, connectors from the app show up by themselves. Type `/mcp` to see them.

## Meta Ads

**Address:** `https://mcp.facebook.com/ads`

**What it does:** reads campaigns, ad sets, ads and results. It can also create and edit them, change audiences and catalogs, and switch ads on. New campaigns start paused, but it can also edit ones that are already running.

**Steps**

1. In the Claude app, add a custom connector (see above) with the address and the name "Meta ads". Leave the advanced and sign in settings blank.
2. Click **Connect** and log in with the Facebook profile that has your ad accounts. Choose the accounts, review the permissions, and save. Meta says you need no developer account and no code.
3. **Block budget changes.** In Meta Business Suite, open Settings, then Integrations, then **Ads MCP server**. Choose the ad account and set "Edit or set budget" to **Blocked**. This needs full control of the business portfolio, and Meta says not everyone has it yet.
4. In Claude, set `ads_update_entity`, `ads_activate_entity`, and every tool with create, update, delete or boost in its name to **Always ask**. If you could not do step 3, this is your only guard.
5. In a new chat, ask: "What ad accounts do I have access to?" Then: "Show spend, results and cost per result by campaign for the last 30 days."

To remove it, disconnect it in Claude, then remove it under Business integrations on Facebook.

**In Claude Code without the app,** Meta asks for your own Meta developer app: `claude mcp add --transport http --client-id YOUR_META_APP_ID meta-ads https://mcp.facebook.com/ads`

Sources: [Meta's setup page](https://www.facebook.com/business/help/1456422242197840), [announcement](https://business.meta.com/news/meta-ads-ai-connectors/), [overview](https://developers.facebook.com/documentation/ads-commerce/ads-ai-connectors/ads-mcp-server/ads-mcp-server-overview), [setup](https://developers.facebook.com/documentation/ads-commerce/ads-ai-connectors/ads-mcp-server/ads-mcp-server-get-started), [tools](https://developers.facebook.com/documentation/ads-commerce/ads-ai-connectors/ads-mcp-server/ads-mcp-server-tools-ad-creation-and-management), [rules](https://developers.facebook.com/documentation/ads-commerce/ads-ai-connectors/ads-mcp-server/ads-mcp-server-rules-best-practices).

## Google Analytics and Search Console

**Addresses**

- Google Analytics: `https://analyticsdata.googleapis.com/mcp/v1`
- Search Console: `https://searchconsole.googleapis.com/mcp`

**What they do:** they read reports. Neither has a tool that changes anything. We asked both servers for their list of tools, and all of them are marked read only.

**Know this first:** both run on Google's own servers. We found no Google page that explains how to set up the Search Console one, so it may change without notice. Google's own [Analytics guide](https://developers.google.com/analytics/devguides/MCP) covers a different version that runs on your computer.

**Steps.** You do this once. It is clicking, not code, but it is fiddly.

1. In [Google Cloud](https://console.cloud.google.com), create a project. Google's guide asks for one with billing turned on.
2. Turn on the **Google Analytics Data API** and the **Google Search Console API**.
3. In Google Auth Platform, open **Clients**, then **Create client**. Choose **Web application**. Under Authorized redirect URIs add `https://claude.ai/api/mcp/auth_callback`. Under Authorized JavaScript origins add `https://claude.ai`. Copy the client ID and the secret.
4. Under **Audience**, choose Internal if your company uses Google Workspace. Otherwise add yourself as a test user. As a test user you have to sign in again every 7 days.
5. In IAM, give yourself the role **MCP Tool User** on the project.
6. In Claude, add each address as a custom connector. For sign in, choose OAuth, then **Your own OAuth client**, and paste the ID and the secret.
7. Ask: "List my Search Console sites." For Analytics, give Claude your property ID, which is in Analytics under Admin, Property details.

If the screen asks for more than viewing, that is Google's list of permissions for the whole service. The tools still only read.

**In Claude Code without the app,** Google's local version works with Analytics. It needs Python 3.10, pipx and Google's `gcloud` tool. It only reads, unless you start it with `--allow-write`. Follow [Google's steps](https://github.com/googleanalytics/google-analytics-mcp#configure-claude-code).

Source for the steps: [Google's guide to connecting its servers to Claude](https://docs.cloud.google.com/mcp/configure-mcp-ai-application), [test users and the 7 days](https://support.google.com/cloud/answer/15549945).

## Google Ads

**What it does:** reads your account's data and results. It can also add and remove negative keywords and labels, add assets, and upload videos to YouTube. Each of these takes two steps: first a dry run, then a confirmation. It cannot touch campaigns, ads, bids or budgets.

**Who can set it up:** someone comfortable with a terminal. We found no ready address hosted by Google. You run it on your computer, or your team hosts it.

**What you need:** Python 3.11, pipx, Google's `gcloud` tool, and a Google Cloud project with the Google Ads API turned on. Then apply for **Explorer** access on the API's overview page, or it only works with test accounts. Google says that review is automatic and mostly approved. Explorer does not include Keyword Planner data. Developer tokens are no longer used.

**Claude Code, read only**

1. Save this as `google-ads-read-only.yaml`. It leaves out every tool that can change something.

   ```yaml
   namespaces:
     customers: true
     search: true
     metadata: true
     labels: false
     assets: false
     criteria: false
   ```

2. Create a desktop OAuth client in Google Cloud, download its file, and sign in:

   ```
   gcloud auth application-default login --scopes=https://www.googleapis.com/auth/adwords,https://www.googleapis.com/auth/cloud-platform --client-id-file=YOUR_CLIENT_FILE.json
   ```

3. Add it, with the full path to each file:

   ```
   claude mcp add google-ads --scope user -e "GOOGLE_APPLICATION_CREDENTIALS=/full/path/credentials.json" -e "GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID" -e "GOOGLE_ADS_MCP_TOOLS_CONFIG=/full/path/google-ads-read-only.yaml" -- pipx run --spec google-ads-mcp==0.0.7 google-ads-mcp
   ```

   If you use a manager account, also add `-e "GOOGLE_ADS_LOGIN_CUSTOMER_ID=YOUR_MANAGER_ID"`.

4. Ask: "List the Google Ads accounts I can reach."

**Claude app:** your team has to host the server first, for example on Google Cloud Run, and allow Claude's address. Then add your own address as a custom connector and leave the client ID and secret empty.

Sources: [Google's guide](https://developers.google.com/google-ads/api/docs/developer-toolkit/mcp-server), [the server's own page](https://github.com/googleads/google-ads-mcp), [access levels](https://developers.google.com/google-ads/api/docs/api-policy/access-levels).

## LinkedIn Ads

We found no official connector for LinkedIn Ads. LinkedIn's [marketing developer pages](https://learn.microsoft.com/en-us/linkedin/marketing/overview) and its [list of recent changes](https://learn.microsoft.com/en-us/linkedin/marketing/integrations/recent-changes) do not mention one.

Many other companies sell one. Those are not LinkedIn's, and you would be giving that company access to your account. Export a CSV from Campaign Manager instead.
