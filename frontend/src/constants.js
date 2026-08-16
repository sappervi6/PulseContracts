// constants.js -- keep these in sync with backend/app/models.py. If you edit
// one without the other, enjoy your silent 422s.

export const CATEGORIES = [
  'scope', 'obligation', 'responsibility', 'schedule', 'submittal',
  'procurement', 'technical', 'dependency', 'site_readiness',
  'testing_acceptance', 'training', 'closeout', 'warranty', 'standard', 'risk',
]

export const CATEGORY_LABELS = {
  scope: 'Scope', obligation: 'Obligations', responsibility: 'Responsibilities',
  schedule: 'Schedule', submittal: 'Submittals', procurement: 'Procurement',
  technical: 'Technical', dependency: 'Dependencies', site_readiness: 'Site Readiness',
  testing_acceptance: 'Testing & Acceptance', training: 'Training', closeout: 'Closeout',
  warranty: 'Warranty & Service', standard: 'Standards & Codes', risk: 'Risk / Exposure',
}

export const REVIEW_STATUSES = [
  'ai_extracted', 'human_review_required', 'accepted', 'rejected',
  'needs_clarification', 'superseded',
]

export const RISK_LEVELS = ['low', 'medium', 'high', 'critical']

export const DOC_TYPES = [
  'Contract', 'Specification', 'Statement of Work', 'Proposal', 'Addendum',
  'Drawing', 'Equipment List', 'Basis of Design', 'General Conditions',
  'Division 01', 'AV Specification', 'Change Order', 'RFI', 'Clarification',
  'Client Requirements', 'Correspondence', 'Unclassified',
]

export const DOC_CLASSIFICATIONS = ['Contractual', 'Specification', 'Reference', 'Informational', 'Superseded']

export const LINKED_RECORD_TYPES = ['Requirement', 'Risk', 'Issue', 'Dependency', 'Task', 'RFI']
