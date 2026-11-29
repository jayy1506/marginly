import { z } from 'zod';

const baseResearchSchema = {
  title: z.string().min(3, "Title must be at least 3 characters").max(255),
  original_work_confirmed: z.literal(true, {
    errorMap: () => ({ message: "You must confirm that the provided research materials are your own original work." }),
  }),
  deadline: z.string().optional(),
  notes: z.string().optional(),
};

export const articleSchema = z.object({
  ...baseResearchSchema,
  word_count: z.coerce.number().min(1, "Target word count must be greater than 0").max(100000),
  research_area: z.string().min(2, "Research area is required"),
  target_journal_or_audience: z.string().min(2, "Target journal or audience is required"),
  citation_style: z.string().min(2, "Citation style is required (e.g. APA, IEEE, Harvard)"),
  help_needed: z.string().min(1, "Please select the deliverable scope required"),
  reference_format_check: z.boolean().optional(),
});

export const journalPaperSchema = z.object({
  ...baseResearchSchema,
  field: z.string().min(2, "Academic discipline/field is required"),
  target_journal_and_template: z.string().min(2, "Target journal and formatting template is required"),
  co_authors: z.string().optional(),
  abstract: z.string().min(10, "Research summary / abstract must be at least 10 characters"),
  methodology_summary: z.string().min(10, "Methodology & findings summary must be at least 10 characters"),
  citation_style: z.string().min(2, "Citation style is required"),
  services_needed: z.string().min(1, "Please select deliverables needed"),
  latex_preference: z.boolean().optional(),
});

export const thesisSchema = z.object({
  ...baseResearchSchema,
  degree_and_university: z.string().min(3, "Degree and University are required (e.g. Ph.D., Stanford University)"),
  department: z.string().min(2, "Department is required"),
  supervisor: z.string().min(2, "Principal Supervisor name is required"),
  page_count: z.coerce.number().min(1, "Target page count must be greater than 0").max(2000),
  chapters_needing_help: z.string().min(2, "Specify chapters to be created or structured"),
  services_needed: z.string().min(1, "Please select required thesis deliverables"),
  formatting_guidelines_note: z.string().optional(),
});

export const projectSchema = z.object({
  ...baseResearchSchema,
  domain: z.string().min(2, "Project domain/topic is required"),
  tech_used: z.string().min(2, "Technologies and tools used are required"),
  report_ppt_needed: z.boolean().optional(),
  services_needed: z.string().min(1, "Please select required project services"),
  code_review_required: z.boolean().optional(),
});
