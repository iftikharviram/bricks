const API = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000'

let accessToken = localStorage.getItem('brick_access_token') || ''
let refreshToken = localStorage.getItem('brick_refresh_token') || ''

export function setTokens(access:string, refresh:string){ accessToken=access; refreshToken=refresh; localStorage.setItem('brick_access_token',access); localStorage.setItem('brick_refresh_token',refresh) }
export function clearTokens(){ accessToken=''; refreshToken=''; localStorage.removeItem('brick_access_token'); localStorage.removeItem('brick_refresh_token') }
export function hasToken(){ return Boolean(accessToken) }

async function request(path:string, options:RequestInit={}, retry=true):Promise<any>{
  const headers = new Headers(options.headers)
  headers.set('Content-Type','application/json')
  if(accessToken) headers.set('Authorization',`Bearer ${accessToken}`)
  const response = await fetch(`${API}${path}`, {...options, headers})
  if(response.status===401 && retry && refreshToken){
    const refreshed = await fetch(`${API}/api/auth/refresh`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({refresh_token:refreshToken})})
    if(refreshed.ok){ const data=await refreshed.json(); setTokens(data.access_token,data.refresh_token); return request(path,options,false) }
    clearTokens()
  }
  const data = await response.json().catch(()=>({detail:'Unexpected server response'}))
  if(!response.ok) throw new Error(data.detail || `Request failed (${response.status})`)
  return data
}

export const api = {
  login:(payload:{tenant_slug:string;username:string;password:string})=>request('/api/auth/login',{method:'POST',body:JSON.stringify(payload)}),
  me:()=>request('/api/auth/me'),
  dashboard:()=>request('/api/dashboard/summary'),
  company:()=>request('/api/company/profile'),
  subscription:()=>request('/api/saas/subscription'),
  users:()=>request('/api/auth/users'),
  permissions:()=>request('/api/auth/me/permissions'),
  roles:()=>request('/api/auth/roles'),
  auditLog:()=>request('/api/auth/audit-log'),
  createUser:(payload:any)=>request('/api/auth/users',{method:'POST',body:JSON.stringify(payload)}),
  updateUserRole:(membership_id:number,role:string)=>request(`/api/auth/users/${membership_id}/role`,{method:'PATCH',body:JSON.stringify({role})}),
  deactivateUser:(membership_id:number)=>request(`/api/auth/users/${membership_id}`,{method:'DELETE'}),
  updateCompany:(name:string)=>request('/api/company/profile',{method:'PATCH',body:JSON.stringify({name})}),
  parties:(search='',role='')=>request(`/api/parties/with-roles?${new URLSearchParams({...(search?{search}:{}),...(role?{role}:{})}).toString()}`),
  createParty:(payload:{name:string;phone:string|null;address:string|null})=>request('/api/parties/',{method:'POST',body:JSON.stringify(payload)}),
  updateParty:(id:number,payload:{name:string;phone:string|null;address:string|null})=>request(`/api/parties/${id}`,{method:'PUT',body:JSON.stringify(payload)}),
  addPartyRole:(id:number,role:string)=>request(`/api/parties/${id}/roles`,{method:'POST',body:JSON.stringify({role})}),
  partyKhata:(id:number)=>request(`/api/accounting/party-khata/${id}`),
  labourers:(type='')=>request(`/api/labour/labourers${type?`?labour_type=${encodeURIComponent(type)}`:''}`),
  createLabourer:(payload:{party_id:number;labour_type:string;payment_method:string;joining_date:string|null})=>request('/api/labour/labourers',{method:'POST',body:JSON.stringify(payload)}),
  labourKhata:(id:number)=>request(`/api/labour/labourers/${id}/khata`),
  labourBalance:(id:number)=>request(`/api/labour/labourers/${id}/balance`),
  createAdvance:(payload:{labourer_id:number;party_id:number;amount:string;advance_date:string;description:string|null})=>request('/api/labour/advances',{method:'POST',body:JSON.stringify(payload)}),
  createAdjustment:(payload:{labourer_id:number;party_id:number;amount:string;adjustment_date:string;description:string|null})=>request('/api/labour/adjustments',{method:'POST',body:JSON.stringify(payload)}),
  productionCircles:(status='')=>request(`/api/production/circles${status?`?status=${encodeURIComponent(status)}`:''}`),
  createProductionCircle:(payload:{circle_number:string;start_date:string;notes:string|null})=>request('/api/production/circles',{method:'POST',body:JSON.stringify(payload)}),
  productionRecords:(circleId:number)=>request(`/api/production/circles/${circleId}/records`),
  createProductionRecord:(circleId:number,payload:{labourer_id:number;production_date:string;quantity:string;stage:string;notes:string|null})=>request(`/api/production/circles/${circleId}/records`,{method:'POST',body:JSON.stringify(payload)}),
  productionSettlements:(circleId:number)=>request(`/api/production/circles/${circleId}/settlements`),
  closeProductionCircle:(circleId:number,settlementDate:string)=>request(`/api/production/circles/${circleId}/close?settlement_date=${encodeURIComponent(settlementDate)}`,{method:'POST'}),
  inventoryItems:()=>request('/api/inventory/items'),
  createInventoryItem:(payload:{name:string;item_type:string;unit:string})=>request('/api/inventory/items',{method:'POST',body:JSON.stringify(payload)}),
  inventoryMovements:(itemId?:number)=>request(`/api/inventory/movements${itemId?`?item_id=${itemId}`:''}`),
  createInventoryMovement:(payload:{inventory_item_id:number;movement_date:string;movement_type:string;quantity:string;unit_cost:string;notes:string|null})=>request('/api/inventory/movements',{method:'POST',body:JSON.stringify(payload)}),
  inventoryStock:()=>request('/api/inventory/stock'),
  inventoryValuation:()=>request('/api/inventory/valuation'),
  customers:()=>request('/api/sales/customers/available'),
  customerFromParty:(partyId:number)=>request(`/api/sales/customers/from-party/${partyId}`,{method:'POST'}),
  suppliers:()=>request('/api/sales/suppliers/available'),
  supplierFromParty:(partyId:number)=>request(`/api/sales/suppliers/from-party/${partyId}`,{method:'POST'}),
  sales:()=>request('/api/sales/'),
  createSale:(payload:any)=>request('/api/sales/',{method:'POST',body:JSON.stringify(payload)}),
  purchases:()=>request('/api/sales/purchases'),
  createPurchase:(payload:any)=>request('/api/sales/purchases',{method:'POST',body:JSON.stringify(payload)}),
  bhattaBatches:()=>request('/api/bhatta/batches'),
  bhattaAvailableCosts:(start_date?:string,end_date?:string)=>request(`/api/bhatta/available-costs?${new URLSearchParams({...start_date?{start_date}:{},...end_date?{end_date}:{}}).toString()}`),
  createBhattaBatch:(payload:{batch_number:string;batch_date:string;input_item_id:number;input_quantity:string;output_item_id:number;output_quantity:string;production_circle_id:number|null;cost_journal_entry_ids:number[];notes:string|null})=>request('/api/bhatta/batches',{method:'POST',body:JSON.stringify(payload)}),
  employees:()=>request('/api/employees/'),
  createEmployee:(payload:any)=>request('/api/employees/',{method:'POST',body:JSON.stringify(payload)}),
  payrollHistory:(employeeId?:number)=>request(`/api/payroll/history${employeeId?`?employee_id=${employeeId}`:''}`),
  processPayroll:(payload:any)=>request(`/api/payroll/process?${new URLSearchParams({employee_id:String(payload.employee_id),party_id:String(payload.party_id),payroll_month:payload.payroll_month,salary:String(payload.salary),...(payload.description?{description:payload.description}:{})}).toString()}`,{method:'POST'}),
  payments:()=>request('/api/party-payments/'),
  createPayment:(payload:any)=>request('/api/party-payments/',{method:'POST',body:JSON.stringify(payload)}),
  expenses:()=>request('/api/expenses/'),
  expenseCategories:()=>request('/api/expenses/categories'),
  createExpense:(payload:any)=>request('/api/expenses/',{method:'POST',body:JSON.stringify(payload)}),
  accounts:()=>request('/api/accounting/accounts'),
  roznamcha:(from_date?:string,to_date?:string)=>request(`/api/accounting/roznamcha?${new URLSearchParams({...from_date?{from_date}:{} ,...to_date?{to_date}:{}}).toString()}`),
  cashBook:(from_date?:string,to_date?:string)=>request(`/api/accounting/cash-book?${new URLSearchParams({...from_date?{from_date}:{} ,...to_date?{to_date}:{}}).toString()}`),
  trialBalance:(start_date?:string,end_date?:string)=>request(`/api/reports/trial-balance?${new URLSearchParams({...start_date?{start_date}:{} ,...end_date?{end_date}:{}}).toString()}`),
  profitLoss:(start_date?:string,end_date?:string)=>request(`/api/reports/profit-loss?${new URLSearchParams({...start_date?{start_date}:{} ,...end_date?{end_date}:{}}).toString()}`),
  generalLedger:(account_id?:number,party_id?:number,start_date?:string,end_date?:string)=>request(`/api/reports/general-ledger?${new URLSearchParams({...account_id?{account_id:String(account_id)}:{},...party_id?{party_id:String(party_id)}:{},...start_date?{start_date}:{},...end_date?{end_date}:{}}).toString()}`),
  balanceSheet:(as_of_date?:string)=>request(`/api/reports/balance-sheet?${new URLSearchParams({...as_of_date?{as_of_date}:{}}).toString()}`),
  financialYears:()=>request('/api/financial-years/'),
  createFinancialYear:(payload:any)=>request('/api/financial-years/',{method:'POST',body:JSON.stringify(payload)}),
  closeFinancialYear:(id:number)=>request(`/api/financial-years/${id}/close`,{method:'POST'}),
  platformTenants:()=>request('/api/saas/platform/tenants'),
  createTenant:(payload:{company_name:string;slug:string;username:string;password:string;full_name:string})=>request('/api/auth/register-tenant',{method:'POST',body:JSON.stringify(payload)}),
  activateTenant:(id:number)=>request(`/api/saas/platform/tenants/${id}/activate`,{method:'POST'}),
  suspendTenant:(id:number)=>request(`/api/saas/platform/tenants/${id}/suspend`,{method:'POST'}),
  updateBilling:(id:number,payload:{monthly_fee:number;currency?:string;auto_renew?:boolean})=>request(`/api/saas/platform/tenants/${id}/billing`,{method:'PATCH',body:JSON.stringify(payload)}),
  logout:()=>request('/api/auth/logout',{method:'POST',body:JSON.stringify({refresh_token:refreshToken})}),
}
