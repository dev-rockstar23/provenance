import { stubDelay, log } from './utils'
import { MOCK_REPORTS, MOCK_ANALYST } from './data'
import type { Report, PaginatedResponse, GenerateReportRequest } from '../types'

let reports = [...MOCK_REPORTS]

export const reportsStub = {
  list: async (): Promise<PaginatedResponse<Report>> => {
    log('GET', '/reports')
    await stubDelay()
    return { items: reports, total: reports.length, page: 1, page_size: 20, total_pages: 1 }
  },

  generate: async (body: GenerateReportRequest): Promise<Report> => {
    log('POST', '/reports')
    await stubDelay(2500, 4000) // simulate PDF generation time
    const uid = `rpt-${Date.now()}-stub`
    const newReport: Report = {
      id: `rep-new-${Date.now()}`,
      report_uid: uid,
      case_id: body.case_id,
      evidence_id: body.evidence_id,
      generated_by: MOCK_ANALYST.id,
      generated_at: new Date().toISOString(),
      report_type: body.report_type,
      metadata_json: { pages: 8, template_version: '1.0', notes: body.notes },
      generated_by_user: MOCK_ANALYST,
    }
    reports = [...reports, newReport]
    return newReport
  },

  getById: async (uid: string): Promise<Report> => {
    log('GET', `/reports/${uid}`)
    await stubDelay()
    const r = reports.find(r => r.report_uid === uid)
    if (!r) throw new Error('Report not found')
    return r
  },

  download: async (uid: string): Promise<string> => {
    log('GET', `/reports/${uid}/download`)
    await stubDelay(500, 1000)
    // In stub mode return a placeholder URL
    console.log(`%c[STUB] PDF download requested for report ${uid} — opening placeholder`, 'color: #F59E0B; font-family: monospace')
    return `https://www.w3.org/WAI/WCAG21/Techniques/pdf/sample.pdf`
  },
}
