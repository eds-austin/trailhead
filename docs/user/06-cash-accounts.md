# 6. Cash accounts

A Stock Trading or Long-term portfolio tracks positions, not the cash beside them. That's deliberate: a trading
portfolio's performance shouldn't depend on how much idle cash happens to sit in the account. But the cash is still
yours, and it earns interest. A Cash portfolio tracks it, and can follow the money your other portfolios move.

## Accounts

A Cash portfolio holds one or more accounts, each of which is either:

- **Savings**: a savings or high-yield account. You enter its APY.
- **Money market fund**: a fund such as SWVXX or VMFXX, entered by its symbol, where one share is worth $1.
  Trailhead takes the fund's yield from Yahoo with each price refresh.

### Add an account

Trailhead starts every account from today's balance, so you don't need to enter its history.

![The New cash account dialog for a savings account named Joint savings at a credit union, with an APY of 3.75%, interest paid on the last day of the month, and a balance today of 12000.00](images/cash-account-dialog.png "A savings account. For a money market fund, choose Money market fund at the top and enter its symbol.")

1. Open the Cash portfolio and choose **＋ New Account** (Ctrl+N).
2. Choose **Savings** or **Money market fund** at the top.
3. Fill in the **Name** and the **Institution**. For a fund, enter its **Fund symbol**.
4. For a savings account, enter the **APY %**. A fund's yield comes from Yahoo; if Yahoo's yield is missing or out of
   date, tick **Enter the yield myself** and type it in.
5. In **Interest paid on**, choose the day the account pays interest each month. It's the last day of the month unless
   you choose another.
6. Enter the **Balance today** and click **Add account**.

### Change the rate

1. Right-click the account and choose **Change rate…**.
2. Enter the new **APY %** (or **Yield %** for a fund) and the date it took effect in **From**.
3. Click **Save**.

Trailhead keeps the rate history, so interest for each day uses the rate in force that day.

### Close an account

1. Right-click the account and choose **Edit account…**.
2. Tick **Account closed** and click **Save**.

Closed accounts keep their history but stop proposing interest, and they're hidden unless you choose **All** above
the table.

## Move money

To record a deposit, a withdrawal or a transfer between two of your accounts:

1. Choose **Move Money** (Ctrl+D).
2. Choose **Deposit**, **Withdrawal** or **Transfer**. Transfer appears once you have two accounts.
3. Choose the **Account** (and the **To account** for a transfer), the **Date** and the **Amount**.
4. Click **Record**.

A transfer appears in both accounts; delete either side and both go.

![The accounts table with High-yield savings unfolded: monthly interest entries and the linked Swing trades portfolio's buy, sales, short sale and cover, newest first, each with the balance after it](images/cash-table.png "An account unfolded to its ledger, newest first, with the running balance after each entry. Some columns are hidden here with Columns, so the table fits the page.")

Unfold an account to see its ledger, newest first, with the running balance after each entry.

## Interest

Trailhead never posts interest on its own. Each month, on the account's payout day, it works out what the account
should have earned, compounding daily on each day's balance at the day's rate, and proposes it in the Action column,
for example *Interest Oct 31 ~$81.40*.

### Confirm interest

1. Click **Confirm interest** in the account's Action column.
2. Enter the **Amount received** from your statement, which is often a few cents different, and the date it was
   **Paid on**.
3. Click **Confirm**.

If the account paid nothing that month, click **Skip this month** instead, so it isn't proposed again.

### True up the balance

Small differences add up: a fee you didn't record, interest that compounds differently, a deposit you missed. Every so
often, check Trailhead's balance against your bank's. Accounts that haven't been trued up for 30 days show **True up
due**, here and on the Dashboard.

![The True up dialog for High-yield savings: an actual balance of 46721.51 against 46,715.09 in the app, a difference of +$6.42, booked as Interest](images/true-up-dialog.png "Trailhead shows its own balance on that date and the difference, and books the difference as interest or an adjustment.")

1. Click **True up** in the account's Action column, or select the account and click **True up** above the table,
   or right-click it and choose **True up…**.
2. Set **Balance on** to the date of your statement, and enter the bank's **Actual balance**.
3. Under **Book the difference as**, choose **Interest** (the default when the difference is positive) or
   **Adjustment**.
4. Click **True up**.

A true-up also settles any interest still waiting to be confirmed for months up to that date, since the bank's balance
already includes it.

## Link a trading portfolio

If your Stock Trading or Long-term portfolio buys and sells through a brokerage cash account, link the two, and the
cash account's balance follows the trades:

- a sale adds its proceeds;
- a buy subtracts its cost;
- a confirmed cash dividend adds its amount;
- for a short (Chapter 3), the short sale adds its proceeds, a cover subtracts its cost, and a dividend you owe
  while short subtracts its amount.

To link them:

1. In the Cash portfolio, select the account and click **Link portfolio** above the table, or right-click the account
   and choose **Link portfolio…**.
2. Choose the **Portfolio** and the date to start from in **From**.
3. Click **Link**.

You can also link from the trading portfolio's settings, with **Settles in** and **From** (Chapter 2). Either way,
only trades and dividends from that date on move money; earlier ones don't.

Linked entries appear in the account's ledger, tagged with the portfolio's name, but they aren't copies: they're
worked out from the trades every time. Edit a trade and the cash balance follows. A dividend you reinvest in full
moves no cash, and neither do shares received in a spin-off.

The linked portfolio shows the account and its balance in a chip at the top of its page; click it to open the Cash
portfolio.

> [!NOTE]
> Cash is never part of a trading portfolio's Deployed / Max, and Trailhead doesn't stop you buying more than the
> account holds. If a buy is larger than the linked balance, the trade dialog warns you, and the Dashboard flags any
> account that goes below zero.

## Read the Cash portfolio

The cards at the top show the **Total cash**, the **Weighted APY** with the interest it would earn in a year,
**Interest earned** and the **Yield earned** it represents in the period, **Net flows** in or out, and **Interest to
confirm**.

Each account's row shows its type, institution or fund symbol, linked portfolios, APY, change and interest over the
period, the yield actually earned, the balance and when it was last trued up.

On the Dashboard, a Cash portfolio's value is its total balance, and its P/L and income are the interest received. Stock
dividends stay with the portfolio that earned them, so nothing is counted twice.

Chapter 7 covers what happens when a company changes underneath you: stock splits, spin-offs and new symbols.
