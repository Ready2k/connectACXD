// The key arrives only through stdin from the dedicated probe identity.
import {readFileSync} from 'node:fs';
import {AgenticCXDesignerClient, ListApplicationsCommand} from 'amazon-connect-acxd-sdk';
const [region, workspaceId] = process.argv.slice(2);
const apiKey = readFileSync(0, 'utf8').trim();
if (!apiKey || !workspaceId || !['eu-west-2', 'us-east-1', 'us-west-2'].includes(region)) process.exit(2);
const client = new AgenticCXDesignerClient({
  region, workspaceId, apiKey, maxAttempts: 2,
  endpoint: 'https://api.acxd.connect.' + region + '.amazonaws.com'
});
try {
  await client.send(new ListApplicationsCommand({maxResults: 1}),
    {abortSignal: AbortSignal.timeout(15000)});
  console.log('ACXD workspace allows ListApplications. No application changed.');
} catch {
  console.error('ACXD read check failed. Check region, workspace and programmatic access.');
  process.exitCode = 1;
} finally {
  client.destroy();
}
