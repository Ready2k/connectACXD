# Junior Designer draft access investigation

## Question for AWS Support

Which workspace permissions are required by CreateFlow when an API user creates a flow with a generative journey node? Does this operation require separate canvas, language, tag or publishing rights? Please identify the exact dependency and a least-privilege configuration for creating an unpublished draft without enabling deployment.

## Reproduction

Tested 20 December 2026 in us-west-2 using amazon-connect-acxd-sdk 0.8.0 and the draft from revision b9f49f9. The API user has one custom role in a single empty sandbox. The six baseline actions are CreateFlow, ListFlows, GetFlow, CreateApplication, ListApplications and GetApplication. The role and user assignment were checked in Designer Admin. ListFlows and ListApplications both succeed. The request uses JuniorSandboxWelcome, en-GB and a four-node flow. No deployment or build was requested.

| Additions to baseline | CreateFlow response |
| --- | --- |
| None | 403 Access denied |
| Update flows only | 403 Access denied |
| Update applications only | 403 Access denied |
| Create a canvas only | 403 Missing permission dependency |
| Create a canvas, list canvases, retrieve canvas details | 403 Missing permission dependency |
| Same three canvas permissions plus Update flows | 403 Missing permission dependency |
| Same three canvas permissions plus Update canvases | 403 Missing permission dependency |
| Same three canvas permissions plus both update permissions | 403 Missing permission dependency |

Both lists remained empty after each test. The API never reached CreateApplication. The original six permissions were restored and verified after reloading the role. No publishing, deletion or administrator permission was granted to the API user.

The workspace audit view showed earlier identifier errors for a hyphenated name. It did not show the later 403s at review time. The observed change in error text does not identify the missing permission. Do not infer a requirement for broader privileges from it.

## Read-only access review

Designer Admin showed 146 checkboxes in the expanded role editor. Exactly six were checked, matching the baseline. Applications and Flows both offered Add conditional logic. No en-GB restriction was visible. Create a canvas, Publish canvases, language updates, translation updates and resource tag updates were unchecked.

GetProgrammaticUser succeeded with the draft key and confirmed one workspace assignment matching both the target workspace ID and the custom role ID displayed in Designer Admin. Account admin was unchecked in the UI. GetRolePermissions (studio), GetRole, ListRoles and ListProgrammaticUsers each returned HTTP 403 with that key. The UI confirms the saved selections. The underlying permission IDs, evaluation conditions and dependency chain remain unverified. ListApplications and ListFlows again returned empty results. No new CreateFlow request was sent.

## Operator notes

Keep workspace IDs, AWS account details, keys and local receipts out of this report. Preserve the failed inventory and reconcile live state before another attempt. Use the original reviewed revision for an unchanged retry. New release inputs need a new plan. Do not run the permission tests as part of routine deployment.
