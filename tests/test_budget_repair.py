from unittest import TestCase
from unittest.mock import Mock
from pathlib import Path
import yaml

from pipeline.budget_repair import inactive, inspect_stack, inspect_change
from tests.test_pipeline import target, ready


class BudgetRepair(TestCase):
    def test_permission_scope(self):
        template = yaml.load(Path("infra/access/budget-deploy.yaml").read_text(), Loader=yaml.BaseLoader)
        policy = template["Resources"]["BudgetDeploy"]["Properties"]["InlinePolicy"]
        cf, budget, handler, ce = policy["Statement"]
        self.assertEqual(cf["Resource"], "BudgetStackArn")
        self.assertTrue(budget["Resource"].endswith(":budget/connect-demos-junior-accounts-monthly"))
        self.assertEqual(handler["Resource"], budget["Resource"])
        self.assertEqual(handler["Condition"]["StringEquals"]["aws:CalledViaLast"],
                         "cloudformation.amazonaws.com")
        self.assertIn("cloudformation:ContinueUpdateRollback", cf["Action"])
        self.assertEqual(ce["Action"], ["ce:ListCostAllocationTags", "ce:UpdateCostAllocationTagsStatus"])
        self.assertNotIn("cloudformation:DeleteStack", cf["Action"])

    def test_rollback_only_accepted_for_budget_repair(self):
        from pipeline.release import check_stack
        stack = dict(ready("budget"), StackStatus="UPDATE_ROLLBACK_COMPLETE")
        check_stack(stack, target(), "budget", budget_repair=True)
        with self.assertRaises(ValueError):
            check_stack(stack, target(), "budget")
        stack["StackStatus"] = "UPDATE_ROLLBACK_FAILED"
        with self.assertRaises(ValueError):
            check_stack(stack, target(), "budget", budget_repair=True)

    def test_billing_keys(self):
        ce = Mock()
        rows = [dict(TagKey="Project", Status="Active"), dict(TagKey="Demo", Status="Inactive")]
        ce.list_cost_allocation_tags.return_value = dict(CostAllocationTags=rows)
        self.assertEqual(inactive(ce), ["Demo"])
        rows.pop()
        with self.assertRaises(ValueError):
            inactive(ce)

    def test_preserve_ownership(self):
        cf = Mock()
        stack = dict(ready("budget"), Tags=[], RoleARN=None)
        cf.describe_stacks.return_value = dict(Stacks=[stack])
        cf.list_stack_resources.return_value = dict(StackResourceSummaries=[dict(
            LogicalResourceId="DemoBudget", ResourceType="AWS::Budgets::Budget",
            PhysicalResourceId="connect-demos-junior-accounts-monthly")])
        self.assertEqual(len(inspect_stack(cf, "stack-1", target())[1]), 7)
        stack["Tags"] = [dict(Key="Owner", Value="someone-else")]
        with self.assertRaises(ValueError):
            inspect_stack(cf, "stack-1", target())

    def test_reject_replacement_or_property_changes(self):
        cf = Mock()
        resource = dict(Action="Modify", LogicalResourceId="DemoBudget",
                        ResourceType="AWS::Budgets::Budget", Replacement="False", Scope=["Tags"])
        cf.describe_change_set.return_value = dict(Status="CREATE_COMPLETE", ExecutionStatus="AVAILABLE",
            StackId="a", ChangeSetId="b", Description="repair", Changes=[dict(ResourceChange=resource)])
        plan = dict(stack="a", change="b", description="repair")
        self.assertTrue(inspect_change(cf, plan))
        for key, value in [("Replacement", "True"), ("Scope", ["Properties"]), ("Action", "Remove")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                resource.update(Replacement="False", Scope=["Tags"], Action="Modify")
                resource[key] = value
                inspect_change(cf, plan)
