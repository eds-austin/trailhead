# 6. Cash accounts

A Stock Trading or Long-term portfolio tracks positions, not the cash beside them. That's deliberate: a trading
portfolio's performance shouldn't depend on how much idle cash happens to sit in the account. But the cash is still
yours, and it earns interest. A Cash portfolio tracks it, and can follow the money your other portfolios move.

## Accounts

A Cash portfolio holds one or more accounts, each of which is either:

- **Savings**: a savings or high-yield account. You enter its APY.
- **Money market fund**: a fund such as SWVXX or VMFXX, entered by its symbol, where one share is worth $1.
  Trailhead takes the fund's yield from Yahoo with each price refresh. If Yahoo's yield is missing or out of date,
  tick **Enter the yield myself** and type it in.

To add one, open the Cash portfolio and choose **＋ New Account** (Ctrl+N). Give it a name, the institution, the type
and the rate, and enter today's balance. Trailhead starts every account from that balance; you don't need to enter
its history.

If the rate changes, right-click the account and choose **Change rate…**, with the date it took effect. Trailhead
keeps the rate history, so interest for each day uses the rate in force that day.

## Moving money

**Move Money** (Ctrl+D) records a deposit, a withdrawal or a transfer between two of your accounts. A transfer
appears in both accounts; delete either side and both go.

Unfold an account to see its ledger, newest first, with the running balance after each entry.

## Interest

Trailhead never posts interest on its own. Each month, on the account's payout day (set under **Interest paid on**;
the last day of the month unless you choose another), it works out what the account should have earned, compounding daily on each day's balance at the
day's rate, and proposes it:

> Interest Oct 31 ~$81.40

Click **Confirm interest** and enter the amount on your statement, which is often a few cents different. If the
account paid nothing that month, choose **Skip this month** so it isn't proposed again.

### Truing up

Small differences add up: a fee you didn't record, interest that compounds differently, a deposit you missed. Every
so often, right-click the account, choose **True up…** and enter the balance your bank shows. Trailhead shows its own
balance on that date and the difference, and records the difference as **Interest** (the default when it's positive)
or as an **Adjustment**.

A true-up also settles any interest still waiting to be confirmed for months up to that date, since the bank's
balance already includes it. Accounts that haven't been trued up for 30 days show **True up due**, here and on the
Dashboard.

## Linking a trading portfolio

If your Stock Trading or Long-term portfolio buys and sells through a brokerage cash account, link the two, and the
cash account's balance follows the trades:

- a sale adds its proceeds;
- a buy subtracts its cost;
- a confirmed cash dividend adds its amount.

Link from the Cash portfolio with **Link portfolio**, or from the trading portfolio's settings with **Settles in** and
a **From** date. Only trades and dividends from that date on move money; earlier ones don't.

Linked entries appear in the account's ledger, tagged with the portfolio's name, but they aren't copies: they're
worked out from the trades every time. Edit a trade and the cash balance follows. A dividend you reinvest in full
moves no cash, and neither do shares received in a spin-off.

The linked portfolio shows the account and its balance in a chip at the top of its page; click it to open the Cash
portfolio.

> [!NOTE]
> Cash is never part of a trading portfolio's Deployed / Max, and Trailhead doesn't stop you buying more than the
> account holds. If a buy is larger than the linked balance, the trade dialog warns you, and the Dashboard flags any
> account that goes below zero.

## The Cash portfolio page

The cards at the top show the total balance, the weighted APY with the interest it would earn in a year, interest
earned and the yield it represents in the period, net money in or out, and interest waiting to be confirmed.

Each account's row shows its type, institution or fund symbol, linked portfolios, APY, change and interest over the
period, the yield actually earned, the balance and when it was last trued up.

To stop using an account, right-click it and choose **Edit account…** to mark it closed. Closed accounts keep their
history but stop proposing interest, and they're hidden unless you choose **All**.

On the Dashboard, a Cash portfolio's value is its total balance, and its P/L and income are the interest received. Stock
dividends stay with the portfolio that earned them, so nothing is counted twice.

Chapter 7 covers what happens when a company changes underneath you: stock splits, spin-offs and new symbols.
