import asyncio
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from otavio.budget import Ledger, Limit, Usage, BudgetBlocked, guarded_call, usd


class BudgetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "budget.sqlite3"
        self.ledger = Ledger(self.path, Limit(100, 1000, 10), Limit(90, 900, 9),
                             {"revisor": Limit(80, 800, 8)})

    def tearDown(self):
        self.temp.cleanup()

    def reserve(self, cost=40, tokens=100, run="artigo"):
        return self.ledger.reserve(run, "revisor", "modelo-teste", Usage(cost, tokens))

    def test_agent_cap(self):
        self.reserve(70)
        with self.assertRaises(BudgetBlocked):
            self.reserve(11)

    def test_month_cap(self):
        self.reserve(70)
        with self.assertRaises(BudgetBlocked):
            self.reserve(31, run="outro artigo")

    def test_release_only_actual_difference(self):
        key = self.reserve(80)
        self.ledger.settle(key, Usage(10, 10))
        self.reserve(70)

    def test_unconfirmed_blocks_after_restart(self):
        key = self.reserve()
        self.ledger.uncertain(key)
        other = Ledger(self.path, self.ledger.monthly, self.ledger.run, self.ledger.agents)
        with self.assertRaises(BudgetBlocked):
            other.reserve("outro", "revisor", "modelo", Usage(1, 1))
        other.settle(key, Usage(20, 50))
        self.reserve(20)

    def test_overrun_persists(self):
        key = self.reserve(10)
        with self.assertRaises(BudgetBlocked):
            self.ledger.settle(key, Usage(11, 100))
        with self.assertRaises(BudgetBlocked):
            self.reserve(1)
        self.assertEqual(self.ledger.summary()[0][4], 11)

    def test_concurrency_atomic(self):
        def attempt(i):
            try:
                self.reserve(60, run=str(i))
                return True
            except BudgetBlocked:
                return False
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt, range(8))), 1)

    def test_denial_does_not_call_provider(self):
        async def paid():
            self.fail("Não deveria chamar o provedor")
        with self.assertRaises(BudgetBlocked):
            asyncio.run(guarded_call(self.ledger, run="a", agent="revisor", model="m",
                upper=Usage(81, 1), invoke=paid, extract_usage=lambda r: r))

    def test_uncertain_on_error(self):
        async def paid():
            raise TimeoutError()
        with self.assertRaises(TimeoutError):
            asyncio.run(guarded_call(self.ledger, run="a", agent="revisor", model="m",
                upper=Usage(1, 1), invoke=paid, extract_usage=lambda r: r))
        self.assertEqual(self.ledger.summary()[0][3], "uncertain")

    def test_token_limit(self):
        with self.assertRaises(BudgetBlocked):
            self.reserve(1, tokens=801)

    def test_money_conversion(self):
        self.assertEqual(usd("0.0000001"), 1)

    def test_run_cap_and_call_cap(self):
        ledger = Ledger(self.path, Limit(100,1000,10), Limit(10,100,2),
                        {"a": Limit(100,1000,10)})
        for _ in range(2):
            key = ledger.reserve("a", "a", "m", Usage(4,4))
            ledger.settle(key, Usage(4,4))
        with self.assertRaises(BudgetBlocked):
            ledger.reserve("a","a","m",Usage(1,1))

if __name__ == "__main__":
    unittest.main()
