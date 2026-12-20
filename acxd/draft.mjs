import assert from 'node:assert/strict';
import {readFileSync, writeFileSync} from 'node:fs';
import {ListApplicationsCommand, ListFlowsCommand, CreateFlowCommand, GetFlowCommand,
        CreateApplicationCommand, GetApplicationCommand} from 'amazon-connect-acxd-sdk';

const load = file => JSON.parse(readFileSync(new URL(file, import.meta.url)));
const flow = load('welcome.json');
const app = load('application.json');

export async function draft(send, apply, record) {
  for (const Command of [ListApplicationsCommand, ListFlowsCommand]) {
    const page = await send(new Command({maxResults: 1}));
    assert.deepEqual(page.items, []);
    assert(!page.nextToken);
  }
  if (!apply) return;
  // Reserve the receipt before writing. Never retry an ambiguous create automatically.
  record({state:'creating-flow', flowId:flow.flowId}, true);
  const created = await send(new CreateFlowCommand(flow));
  assert.equal(created.flowId, flow.flowId);
  const saved = await send(new GetFlowCommand({flowIdentifier: flow.flowId}));
  assert.equal(saved.flowId, flow.flowId);
  assert.deepEqual(saved.nodes, flow.nodes);
  record({state:'creating-application', flowId:flow.flowId});
  const {applicationId} = await send(new CreateApplicationCommand(app));
  assert(applicationId);
  record({state:'checking', flowId:flow.flowId, applicationId});
  const actual = await send(new GetApplicationCommand({applicationIdentifier:applicationId}));
  assert.equal(actual.applicationId, applicationId);
  assert.equal(actual.name, app.name);
  assert.equal(actual.settings.languageCode, app.settings.languageCode);
  assert.equal(actual.flows.length, 1);
  assert.equal(actual.flows[0].flowId, flow.flowId);
  const defaults = actual.settings.defaultFlows;
  assert.equal((defaults.welcome ?? defaults['ACXD.Welcome']).flowId, flow.flowId);
  record({state:'verified', flowId:flow.flowId, applicationId});
}

export function receipt(approval) {
  return (data, first=false) => writeFileSync('.release/designer.inventory.json',
    JSON.stringify({...data, approval}), {mode:0o600, flag:first?'wx':'w'});
}
