export type OrganizationRole = 'org_admin' | 'org_member'
export type ProjectRole =
  | 'main_contractor'
  | 'subcontractor'
  | 'consultant'
  | 'principal_agent'
  | 'quantity_surveyor'
  | 'client'
export type ProjectStatus = 'draft' | 'active' | 'completed' | 'archived'
export type DocumentStatus = 'current' | 'superseded' | 'archived'
export type RFIStatus = 'open' | 'closed'
export type CommercialStage =
  | 'instruction'
  | 'variation'
  | 'payment_application'
  | 'certificate'
  | 'payment'
export type CommercialStatus =
  | 'draft'
  | 'submitted'
  | 'approved'
  | 'rejected'
  | 'issued'
  | 'paid'

export interface User {
  id: string
  tenant_id: string
  email: string
  role: OrganizationRole
  platform_role: 'platform_admin' | null
}

export interface AuthResponse {
  access_token: string
  token_type: 'bearer'
  expires_in: number
  user: User
}

export interface Project {
  id: string
  name: string
  reference: string
  status: ProjectStatus
  original_contract_sum: string
  retention_percentage: string
  currency: string
  created_at: string
  role: ProjectRole | null
}

export interface Document {
  id: string
  project_id: string
  originating_tenant_id: string | null
  originating_tenant_name: string | null
  title: string
  file_url: string
  revision: number
  status: DocumentStatus
  created_at: string
  revision_history: DocumentRevision[]
}

export interface DocumentRevision {
  id: string
  document_id: string
  revision: number
  title: string
  file_url: string
  created_by_user_id: string | null
  created_at: string
}

export interface RFI {
  id: string
  project_id: string
  document_id: string
  title: string
  description: string
  status: RFIStatus
  response: string | null
  assigned_to_user_id: string | null
  responded_by_user_id: string | null
  responded_at: string | null
  closed_at: string | null
  created_at: string
}

export interface ProjectMember {
  user_id: string
  email: string
  tenant_id: string
  role: ProjectRole
  created_at: string
}

export interface ProjectInvitation {
  id: string
  project_id: string
  email: string
  role: ProjectRole
  expires_at: string
  accepted_at: string | null
  created_at: string
}

export interface CreatedProjectInvitation extends ProjectInvitation {
  token: string
}

export interface InvitationDetails {
  email: string
  role: ProjectRole
  project_name: string
  project_reference: string
  expires_at: string
}

export interface CommercialRecord {
  id: string
  project_id: string
  stage: CommercialStage
  status: CommercialStatus
  predecessor_id: string | null
  title: string
  description: string
  amount: string | null
  currency: string
  due_date: string | null
  payment_reference: string | null
  paid_at: string | null
  created_by_user_id: string | null
  created_at: string
  updated_at: string
}

export interface ProjectDetail extends Project {
  documents: Document[]
  rfis: RFI[]
  commercial_records: CommercialRecord[]
}

export type InstructionStatus = 'issued' | 'acknowledged' | 'closed'
export type VariationStatus =
  | 'proposed'
  | 'submitted'
  | 'under_review'
  | 'assessed'
  | 'approved'
  | 'rejected'
  | 'certified'
export type PaymentApplicationStatus =
  | 'submitted'
  | 'under_review'
  | 'certified'
  | 'rejected'
export type PaymentCertificateStatus = 'issued' | 'paid_tracked' | 'disputed'

export interface Instruction {
  id: string
  project_id: string
  reference_number: string
  title: string
  details: string
  issued_by_user_id: string
  issued_by_role: string
  issued_at: string
  status: InstructionStatus
  acknowledged_by_user_id: string | null
  acknowledged_at: string | null
  linked_rfi_id: string | null
  supporting_document_id: string | null
}

export interface Variation {
  id: string
  project_id: string
  variation_number: string
  title: string
  description: string
  source_instruction_id: string | null
  source_rfi_id: string | null
  proposed_by_user_id: string
  submitted_by_user_id: string | null
  submitted_at: string | null
  status: VariationStatus
  claimed_amount: string
  assessed_amount: string | null
  certified_amount: string | null
  qs_assessed_by_user_id: string | null
  qs_assessed_at: string | null
  approved_by_user_id: string | null
  approved_at: string | null
  rejection_reason: string | null
  supporting_document_id: string | null
  payment_certificate_id: string | null
  created_at: string
}

export interface PaymentApplication {
  id: string
  project_id: string
  application_number: string
  period_start: string
  period_end: string
  submitted_by_user_id: string
  submitted_at: string
  claimed_amount: string
  status: PaymentApplicationStatus
  notes: string | null
}

export interface PaymentCertificate {
  id: string
  project_id: string
  payment_application_id: string
  certificate_number: string
  certified_amount: string
  retention_amount: string
  certified_by_user_id: string
  certified_at: string
  status: PaymentCertificateStatus
  payment_status_reference: string | null
}

export interface CommercialSummary {
  original_contract_sum: string
  approved_variations: string
  pending_variations: string
  revised_contract_sum: string
  certified_to_date: string
  retention_held: string
  outstanding_variations: Array<{
    id: string
    variation_number: string
    title: string
    status: VariationStatus
    claimed_amount: string
  }>
  open_rfis_count: number
  pending_instructions_count: number
}

export interface Notification {
  id: string
  user_id: string
  tenant_id: string
  project_id: string
  title: string
  message: string
  action_url: string
  is_read: boolean
  created_at: string
}
