export type OrganizationRole = 'org_admin' | 'org_member'
export type ProjectRole =
  | 'main_contractor'
  | 'subcontractor'
  | 'consultant'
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
  created_at: string
  role: ProjectRole | null
}

export interface Document {
  id: string
  project_id: string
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
