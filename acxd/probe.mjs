// The key arrives only through stdin from the dedicated probe identity.
import {readFileSync} from 'node:fs';
import {AgenticCXDesignerClient, ListApplicationsCommand, ListFlowsCommand} from 'amazon-connect-acxd-sdk';
import {draft, receipt} from './draft.mjs';
const [region, workspaceId, operation, approval] = process.argv.slice(2);
const apiKey = readFileSync(0, 'utf8').trim();
if (!apiKey || !workspaceId || !['eu-west-2', 'us-east-1', 'us-west-2'].includes(region)) process.exit(2);
const client = new AgenticCXDesignerClient({
  region, workspaceId, apiKey, maxAttempts: 1,
  endpoint: 'https://api.acxd.connect.' + region + '.amazonaws.com'
});
try {
  if (operation === 'draft-plan' || operation === 'draft-apply') {
    const apply = operation === 'draft-apply';
    if (apply && !/^[a-f0-9]{64}$/.test(approval ?? '')) throw new Error();
    await draft(cmd => client.send(cmd, {abortSignal: AbortSignal.timeout(12000)}), apply, receipt(approval));
    console.log(apply ? 'Draft readback verified.' : 'Workspace empty. No writes.');
  } else {
  const apps = await client.send(new ListApplicationsCommand({maxResults: 1}),
    {abortSignal: AbortSignal.timeout(15000)});
  const flows = await client.send(new ListFlowsCommand({maxResults: 1}),
    {abortSignal: AbortSignal.timeout(15000)});
  if (![apps, flows].every(result => Array.isArray(result.items))) throw new Error();
  console.log('Designer application and flow reads verified.');
  console.log([apps, flows].every(result => !result.items.length && !result.nextToken)
    ? 'No visible applications or flows.' : 'Existing resources visible. Check ownership before writing.');
  }
} catch (error) {
  if (error.name === 'ValidationException' && error.message === 'flowId is not in the expected format.') {
    console.error('Designer rejected the flow identifier format.');
  } else if (Number.isInteger(error.$metadata?.httpStatusCode)) {
    console.error('Designer HTTP status', error.$metadata.httpStatusCode);
  }
  console.error('Designer operation stopped. Inspect workspace and private receipt before retrying.');
  process.exitCode = 1;
} finally {
  client.destroy();
}
