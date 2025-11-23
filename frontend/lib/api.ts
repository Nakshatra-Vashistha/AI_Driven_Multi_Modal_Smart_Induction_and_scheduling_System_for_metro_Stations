export const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export interface ScheduleRequest {
  data_file_path?: string
  trains_needed: number
  available_cleaning_bays: number
  available_cleaning_staff: number
  available_stabling_bays: number
  optimization_steps: number
  use_llm_strategy: boolean
  use_llm_explanation: boolean
  date?: string
  default_weights?: Record<string, number>
  llm_constraints?: Record<string, any>
}

export interface SystemStatus {
  status: string
  last_schedule_time?: string
  eligible_trains?: number
  schedule_generated?: number
  message?: string
}

export class MetroAPI {
  static async generateSchedule(config: ScheduleRequest) {
    const response = await fetch(`${API_BASE_URL}/api/v1/schedule`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(config),
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }

  static async getSystemStatus(): Promise<SystemStatus> {
    const response = await fetch(`${API_BASE_URL}/api/v1/status`)

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }

  static async getAvailableDates() {
    const response = await fetch(`${API_BASE_URL}/api/v1/available-dates`)

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }

  static async submitFeedback(feedbackData: Record<string, any>) {
    const response = await fetch(`${API_BASE_URL}/api/v1/feedback`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(feedbackData),
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }

  static async runSimulation(scenarioConfig: Record<string, any>) {
    const response = await fetch(`${API_BASE_URL}/api/v1/simulate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(scenarioConfig),
    })

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`)
    }

    return response.json()
  }
}