# One ID for each campaign idea

One idea often runs as an ad, an email, a post and a page, each with its own name. Give the idea an ID, put the same ID in all of them, and pass it to the CRM. Then you can see what the idea cost and which customers came through it.

This is a house format. No platform requires it. Platform facts link to the company's own page, read on 24 December 2026.

## The ID

```
idea014
```

- The word `idea` and three digits. Small letters everywhere, because Google Analytics treats capitals as a different value. [Google](https://support.google.com/analytics/answer/10917952?hl=en)
- **One idea is one reason to buy, for one kind of person.** A new reason or a new audience gets a new ID. A new image, size, wording or channel keeps the old one. Tell those apart by the version in the ad name.
- Never use an ID twice, even after the idea is stopped.
- Keep one list: ID, the idea in plain words, the date, and where it runs. Only that list explains the ID.
- It names an idea, never a person. Do not put customer details in a link.

## Where it goes

| Place | What to write |
|-|-|
| **Link** | `?utm_source=linkedin&utm_medium=paid_social&utm_campaign=idea014&utm_content=slowreports_v1` |
| **Ad name** | At the end: `SlowReports \| Video \| v1 \| idea014` |
| **Landing page** | A hidden form field that reads `utm_campaign` from the address |
| **CRM** | Two fields. **First idea** is written once and never changed. **Latest idea** is replaced each time. Copy the first idea to the deal when the deal is made |

Leave the campaign name in its usual format. A campaign can hold several ideas. The ID goes on the smallest thing that carries one idea.

**Is `utm_campaign` already in use?** If your reports, or a tool, put the campaign name there, leave it and put the ID in `utm_content` instead. Choose one place and use it in every channel. The hidden field then reads `utm_content`.

**No ID on a lead?** Write `unknown`. Do not work it out from the date or the page, and do not let an assistant guess.

## On each platform

| Platform | Name | Link |
|-|-|-|
| **Google Ads** | Ad group or asset group, one idea in each: `ReadyToBuy \| Pricing \| idea014` | **Final URL suffix** of that ad group or asset group. Type the parameters without a question mark. [Ad groups](https://support.google.com/google-ads/answer/9054021?hl=en), [asset groups](https://support.google.com/google-ads/answer/16176749?hl=en) |
| **LinkedIn Ads** | Ad: `SlowReports \| v1 \| idea014` | The address of each ad. Tracking parameters set on the ad set go on every ad in it, so use them for the ID only if the whole ad set is one idea. Do not write the same parameter in both places. They do not work on Message and Conversation Ads, so put the ID in the link there. [LinkedIn](https://learn.microsoft.com/en-us/linkedin/marketing/integrations/ads-reporting/dynamic-utm-tracking?view=li-lms-2026-10) |
| **Meta Ads** | Ad: `SlowReports \| Video \| v1 \| idea014` | URL parameters of each ad. **Type the ID as fixed text.** Parameters that insert a name, such as `{{ad.name}}`, use the name the ad had when it was first published, so adding the ID to a live ad's name does not change its links. [Meta](https://developers.facebook.com/documentation/ads-commerce/instagram/ads-api/guides/url-tags-for-tracking) |
| **Email, social, partners, QR codes** | The name of the send or post | The same link format |

- **Google Analytics with Google Ads:** with auto-tagging on, Analytics takes the campaign from Google Ads and not from your link. [Google](https://support.google.com/analytics/answer/11242870?hl=en) Keep auto-tagging on. The ID in the link is still there for the form to read.
- **Lead forms inside LinkedIn:** nobody visits your page. Add the ID as a hidden field on the form, and use one form for each idea. A form takes up to 20 hidden fields. [LinkedIn](https://learn.microsoft.com/en-us/linkedin/marketing/lead-sync/lead-sync-schema?view=li-lms-2026-10)
- **Lead forms inside Meta:** a lead comes with the ID of its ad. Look up that ad's name to find the idea. [Meta](https://developers.facebook.com/documentation/ads-commerce/marketing-api/guides/lead-ads/retrieving)
- **HubSpot ad tracking** writes its own `utm_campaign`, with the campaign name, on [Google](https://knowledge.hubspot.com/ads/track-and-report-on-google-ads-in-hubspot), [LinkedIn](https://knowledge.hubspot.com/ads/track-and-report-on-your-linkedin-ads-in-hubspot) and [Meta](https://knowledge.hubspot.com/ads/track-facebook-ads-in-hubspot) ads. Use `utm_content` for the ID on LinkedIn and Meta, and test one ad first, because HubSpot's pages do not say if an added parameter is kept. On Google Ads, HubSpot says not to add your own parameters at ad group or ad level. There, make one page for each idea and give the hidden field on that page the ID as its fixed value. It then counts everyone who fills in that page, not only people from the ad.

## In each form tool

The hidden field reads the address of the page the form is on. If people click to another page first, the ID is gone. Put the form on the page the ad opens, or ask a developer to keep the ID until the form, with the visitor's cookie choice respected.

| Tool | What to do |
|-|-|
| **HubSpot** | Make a contact property with the internal name `utm_campaign`, add it to the form, and turn on **Hidden field**. HubSpot fills it from the address. [Address](https://knowledge.hubspot.com/forms/can-i-auto-populate-form-fields-through-a-query-string), [hidden fields](https://knowledge.hubspot.com/forms/pass-contact-property-values-with-hidden-form-fields) |
| **Typeform** | **Workflow** panel, **+** under **Pull data in**, turn on `utm_campaign`, save, then publish. For a form inside your page, also turn on **Read URL parameters** in the **Advanced** panel. [Link](https://help.typeform.com/hc/en-us/articles/360050914311-Source-tracking-through-URL-parameters), [inside a page](https://help.typeform.com/hc/en-us/articles/4406211186580-Dynamically-pass-UTM-values-from-a-URL-to-an-embedded-form-for-advanced-users) |
| **Calendly** | No field needed. It saves the five standard UTM values with the booking, and no others. That is why the ID goes in one of them. [Calendly](https://calendly.com/help/how-to-source-track-your-calendly-embed-with-utm-parameters) |
| **Contact Form 7** | Add `[hidden utm_campaign default:get]` to the form and `[utm_campaign]` to the email it sends. [Values from the address](https://contactform7.com/getting-default-values-from-the-context/), [hidden field](https://contactform7.com/hidden-field/) |
| **WPForms** | Hidden Field, **Advanced**, **Default Value**: `{query_var key="utm_campaign"}`. The Hidden Field needs a paid plan. [WPForms](https://wpforms.com/wpforms-hidden-field/) |
| **Marketo Engage** | Hidden field, **Edit** next to **Autofill**, **URL Parameter**, Parameter Name `utm_campaign`. [Adobe](https://experienceleague.adobe.com/en/docs/marketo/using/product-docs/demand-generation/forms/form-fields/set-a-hidden-form-field-value) |

Most form tools fill one field and replace it next time. That is **Latest idea**. Set **First idea** with a rule in the CRM: copy the value only if the field is empty.

## Test it once for each form

1. Open the landing page with `?utm_campaign=idea999` at the end of the address. If the address already has a `?`, use `&`.
2. Submit the form with test details. Both CRM fields should say `idea999`.
3. Submit again with `idea998`. First idea stays `idea999`, Latest idea becomes `idea998`.
4. Click a real ad preview and check that the address still holds the ID when the page has loaded. Redirects and link shorteners can remove it.
5. Delete the test person.

## Reading the result

Add up spend by the ID in the ad names, and customers by **First idea**. Put the unknown share next to every total. If a quarter of customers are unknown, the order of the ideas is not settled.

The ID shows which idea's link or page someone came through. It does not prove that the idea caused the sale. For that, you need a test where some people do not see it.
