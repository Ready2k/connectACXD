// The key arrives only through stdin from the dedicated probe identity.
import {readFileSync} from 'node:fs';
import {AgenticCXDesignerClient, ListApplicationsCommand, ListFlowsCommand} from 'amazon-connect-acxd-sdk';
const [region, workspaceId] = process.argv.slice(2);
const apiKey = readFileSync(0, 'utf8').trim();
if (!apiKey || !workspaceId || !['eu-west-2', 'us-east-1', 'us-west-2'].includes(region)) process.exit(2);
const client = new AgenticCXDesignerClient({
  region, workspaceId, apiKey, maxAttempts: 2,
  endpoint: 'https://api.acxd.connect.' + region + '.amazonaws.com'
});
try {
  const apps = await client.send(new ListApplicationsCommand({maxResults: 1}),
    {abortSignal: AbortSignal.timeout(15000)});
  const flows = await client.send(new ListFlowsCommand({maxResults: 1}),
    {abortSignal: AbortSignal.timeout(15000)});
  if (![apps, flows].every(result => Array.isArray(result.items))) throw new Error();
  console.log('Designer application and flow reads verified.');
  console.log([apps, flows].every(result => !result.items.length && !result.nextToken)
    ? 'No visible applications or flows.' : 'Existing resources visible. Check ownership before writing.');
} catch {
  console.error('ACXD read check failed. Check region, workspace and programmatic access.');
  process.exitCode = 1;
} finally {
  client.destroy();
}
