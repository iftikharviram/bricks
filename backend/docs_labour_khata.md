# Labour Khata and Settlement Rules

The labour Khata is backed by the accounting journal. The application never maintains a second independent balance table.

## Sign convention

For the combined Khata:

- **Naam** = journal debit for the labour party.
- **Jama** = journal credit for the labour party.
- **Baaqi > 0** = labourer owes the company.
- **Baaqi < 0** = company owes the labourer.

The API also exposes separate balances:

- `advance_balance`: outstanding Labour Advances asset.
- `payable_balance`: wages payable to the labourer.
- `net_payable`: payable minus outstanding advance.

## Advance

When a labourer takes Rs. 20,000:

- Labour Advances DR 20,000
- Cash CR 20,000

The Khata therefore shows Rs. 20,000 Naam.

## Adjustment

An adjustment moves an agreed amount from the outstanding advance into the labour payable side. It does **not** create extra earnings.

For a Rs. 15,000 adjustment:

- Labour Payable DR 15,000
- Labour Advances CR 15,000

The system refuses an adjustment larger than the outstanding advance as of the adjustment date.

## Production earning

If the labourer earns Rs. 90,000:

- Labour Cost DR 90,000
- Labour Payable CR 90,000

With a Rs. 20,000 advance, the net amount owed after earning is Rs. 70,000. If Rs. 15,000 of the advance was adjusted, the advance component becomes Rs. 5,000 and the payable component becomes Rs. 75,000; the net amount remains Rs. 70,000.

## Settlement

A production-circle settlement is a snapshot. It does not repost advances or adjustments. Those transactions were already posted when they occurred. Circle finalization only posts the production earning, creates the settlement snapshot, calculates Jamadaar commission, and completes the circle.

## Payment

Payment is a real accounting transaction, not just a status change. A payment reduces Labour Payable and Cash. The system prevents payment above the labourer's net payable balance.

A settlement can therefore move:

`draft -> finalized -> paid`

and partial payments leave the settlement finalized until its net payable has been fully paid.

## Historical safety

Finalized production circles are not recalculated from current rates. Production records retain the rate used at entry time, and group membership is evaluated against the production date for Jamadaar commission.
