// Only an in-memory request handler may receive these draft writes.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import {
  AgenticCXDesignerClient, CreateApplicationCommand, CreateFlowCommand,
  LanguageCode, MessageType
} from 'amazon-connect-acxd-sdk';

const load = file => JSON.parse(readFileSync(new URL(file, import.meta.url)));
const flow = load('welcome.json');
const application = load('application.json');
// Designer audit validation for the underlying intentId accepts ASCII letters only.
const flowIdPattern = /^[A-Za-z]+$/;
assert.match(flow.flowId, flowIdPattern);
for (const invalid of ['junior-sandbox-welcome', 'Junior8', 'Junior_Accounts', '']) {
  assert.doesNotMatch(invalid, flowIdPattern);
}
assert(Object.values(LanguageCode).includes(flow.mainLanguageCode));
assert.equal(application.settings.languageCode, flow.mainLanguageCode);
assert.deepEqual(application.flows, [{flowId: flow.flowId}]);
assert.deepEqual(application.settings.defaultFlows, {welcome: application.flows[0]});

let node = Object.values(flow.nodes).find(n => n.type === 'start');
const visited = new Set();
for (const type of ['start', 'basic', 'generative_journey', 'end']) {
  assert.equal(node.type, type);
  assert.equal(flow.nodes[node.nodeId], node);
  if (type === 'generative_journey') {
    const agent = node.metadata.generativeJourney;
    assert.equal(agent.maxSteps, 6);
    assert.equal(agent.tools, undefined);
    assert.equal(agent.dataCapture, undefined);
    assert.equal(node.metadata.voiceSettings.interruptionEnabled, true);
    assert.equal(node.childNodes[0].name, agent.exitConditions[0].name);
  }
  visited.add(node.nodeId);
  for (const msg of node.messages ?? []) {
    assert.equal(msg.type, MessageType.TEXT);
    assert(msg.body.trim());
  }
  assert.equal(node.childNodes?.length ?? 0, type === 'end' ? 0 : 1);
  node = flow.nodes[node.childNodes?.[0].nodeId];
}
assert.equal(visited.size, Object.keys(flow.nodes).length);

const sent = [];
const client = new AgenticCXDesignerClient({
  region: 'us-east-1', apiKey: 'offline', workspaceId: 'offline',
  maxAttempts: 1, requestHandler: {
    async handle(request) {
      sent.push(JSON.parse(new TextDecoder().decode(request.body)));
      return {response: {statusCode: 200, headers: {}, body: Buffer.from('{}')}};
    }
  }
});
await client.send(new CreateFlowCommand(flow));
await client.send(new CreateApplicationCommand(application));
const wireApp = structuredClone(application);
wireApp.settings.defaultFlows = {"ACXD.Welcome": application.flows[0]};
assert.deepEqual(sent, [flow, wireApp]);
console.log('ACXD draft graph and SDK request bodies checked offline.');

const {draft} = await import('./draft.mjs');
const calls = [];
const fake = async cmd => {
  calls.push(cmd.constructor.name);
  if (cmd.constructor.name.startsWith('List')) return {items: []};
  if (cmd.constructor.name.includes('Flow')) return flow;
  return {...application, applicationId:'test'};
};
await draft(fake, false);
assert.deepEqual(calls.splice(0), ['ListApplicationsCommand', 'ListFlowsCommand']);
await assert.rejects(draft(async () => ({items:[{}]}), true, () => {}));
const states = [];
await draft(fake, true, row => states.push(row.state));
assert.deepEqual(calls, ['ListApplicationsCommand','ListFlowsCommand','CreateFlowCommand',
  'GetFlowCommand','CreateApplicationCommand','GetApplicationCommand']);
assert.equal(states.at(-1), 'verified');
