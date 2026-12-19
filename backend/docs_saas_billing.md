# Brick ERP SaaS Billing Design

## Commercial rule
One company = one subscription = one fixed monthly fee.

The fee is independent of:
- number of users
- number of employees
- number of bhattas
- number of production records
- storage volume
- API calls

## Access rule
- Trial/active: complete ERP available.
- Suspended/cancelled/expired: ERP access blocked at authentication/tenant level.
- Roles/permissions still control employee actions inside an active company.

## Future payment integration
Payment gateway integration must be server-side. A successful payment provider webhook updates the subscription; the frontend only displays the resulting status.
