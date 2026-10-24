"""Private VC ledger. Only trusted, verified game-completion adapters may call it.

Not an NBA2K20 protocol handler or an in-game balance writer.
"""
import json
from contextlib import closing
from pathlib import Path
import re
import sqlite3


def load_reward_policy(path):
    with Path(path).open('rb') as incoming:
        raw = incoming.read(4097)
    if len(raw) > 4096:
        raise ValueError('reward policy exceeds bound')
    policy = json.loads(raw)
    if not isinstance(policy, dict) or set(policy) != {'completed_nba_game_vc'}:
        raise ValueError('unexpected reward policy')
    amount = policy['completed_nba_game_vc']
    if type(amount) is not int or not 0 <= amount <= 1000000:
        raise ValueError('invalid game reward')
    return amount


class CareerRewardLedger:
    def __init__(self, database, *, game_reward_vc):
        if type(game_reward_vc) is not int or not 0 <= game_reward_vc <= 1000000:
            raise ValueError('invalid game reward')
        self.database = Path(database)
        self.database.parent.mkdir(parents=True, exist_ok=True)
        self.game_reward_vc = game_reward_vc
        with closing(self._connect()) as connection:
            connection.execute('''CREATE TABLE IF NOT EXISTS game_rewards (
                account TEXT NOT NULL, career TEXT NOT NULL, season TEXT NOT NULL,
                scheduled_game TEXT NOT NULL, amount INTEGER NOT NULL CHECK(amount >= 0),
                PRIMARY KEY(account, career, season, scheduled_game))''')
            connection.commit()

    def _connect(self):
        connection = sqlite3.connect(self.database, timeout=10)
        connection.execute('PRAGMA synchronous=FULL')
        return connection

    @staticmethod
    def _identifier(value):
        if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9_.:-]{1,96}', value):
            raise ValueError('invalid canonical identity')
        return value

    def balance(self, account):
        account = self._identifier(account)
        with closing(self._connect()) as connection:
            return connection.execute('SELECT COALESCE(SUM(amount),0) FROM game_rewards WHERE account=?',
                                      (account,)).fetchone()[0]

    def credit_completed_game(self, *, account, career, season, scheduled_game,
                              competition, completion_verified):
        # The protocol adapter must authenticate account ownership and derive a
        # stable schedule identity from verified results, never a caller nonce.
        if completion_verified is not True or competition not in ('nba_regular', 'nba_playoffs'):
            raise ValueError('verified completed NBA game required')
        identity = tuple(self._identifier(v) for v in (account, career, season, scheduled_game))
        connection = self._connect()
        try:
            connection.execute('BEGIN IMMEDIATE')
            existing = connection.execute('''SELECT amount FROM game_rewards WHERE
                account=? AND career=? AND season=? AND scheduled_game=?''', identity).fetchone()
            if existing is None:
                connection.execute('INSERT INTO game_rewards VALUES (?,?,?,?,?)',
                                   identity + (self.game_reward_vc,))
                credited = self.game_reward_vc
            else:
                credited = 0
            balance = connection.execute('SELECT COALESCE(SUM(amount),0) FROM game_rewards WHERE account=?',
                                         (account,)).fetchone()[0]
            connection.commit()
            return {'credited_vc': credited, 'duplicate': existing is not None, 'balance_vc': balance}
        except BaseException:
            connection.rollback()
            raise
        finally:
            connection.close()
