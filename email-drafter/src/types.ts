/**
 * Types for Pain Point Report (output of ResearchCompanyTriggers) and email drafts.
 */

export type JobPostingItem = {
  title: string;
  url: string;
  snippet: string;
  relevance: string;
};

export type SecurityNewsItem = {
  headline: string;
  url: string;
  date: string | null;
  snippet: string;
};

export type KeyContactItem = {
  name: string;
  title: string;
  source: string;
};

export type PainPointReport = {
  companyName: string;
  researchedAt: string;
  jobPostings: JobPostingItem[];
  securityNews: SecurityNewsItem[];
  keyContacts: KeyContactItem[];
  summaryTriggers: string;
};

export type EmailVariation = {
  subject: string;
  body: string;
  triggerUsed: string;
};

export type DraftOutreachResult = {
  companyName: string;
  variations: EmailVariation[];
  productPitch?: string;
};
