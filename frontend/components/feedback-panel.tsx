"use client"

import { useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Slider } from "@/components/ui/slider"
import { Checkbox } from "@/components/ui/checkbox"
import { Send, Loader2, CheckCircle, AlertTriangle } from "lucide-react"
import { MetroAPI } from "@/lib/api"

interface FeedbackData {
  schedule_id: string
  execution_date: string
  performance_score: number
  issues_encountered: string[]
  actual_vs_planned: Record<string, number>
  branding_performance: Record<string, number>
  stabling_efficiency: number
  suggested_weight_adjustments: Record<string, number>
}

export function FeedbackPanel() {
  const [feedback, setFeedback] = useState<FeedbackData>({
    schedule_id: "",
    execution_date: new Date().toISOString().split("T")[0],
    performance_score: 0.8,
    issues_encountered: [],
    actual_vs_planned: {},
    branding_performance: {},
    stabling_efficiency: 0.8,
    suggested_weight_adjustments: {},
  })

  const [loading, setLoading] = useState(false)
  const [success, setSuccess] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [newIssue, setNewIssue] = useState("")

  const commonIssues = [
    "Delayed departure",
    "Cleaning overrun",
    "Maintenance issue",
    "Shunting complexity higher than expected",
    "Branding contract breach",
    "Staff shortage",
    "Equipment failure",
  ]

  const submitFeedback = async () => {
    setLoading(true)
    setError(null)
    setSuccess(false)

    try {
      const response = await MetroAPI.submitFeedback(feedback)
      setSuccess(true)

      // Reset form after successful submission
      setTimeout(() => {
        setFeedback({
          schedule_id: "",
          execution_date: new Date().toISOString().split("T")[0],
          performance_score: 0.8,
          issues_encountered: [],
          actual_vs_planned: {},
          branding_performance: {},
          stabling_efficiency: 0.8,
          suggested_weight_adjustments: {},
        })
        setSuccess(false)
      }, 3000)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit feedback")
    } finally {
      setLoading(false)
    }
  }

  const addIssue = (issue: string) => {
    if (issue && !feedback.issues_encountered.includes(issue)) {
      setFeedback({
        ...feedback,
        issues_encountered: [...feedback.issues_encountered, issue],
      })
    }
  }

  const removeIssue = (issue: string) => {
    setFeedback({
      ...feedback,
      issues_encountered: feedback.issues_encountered.filter((i) => i !== issue),
    })
  }

  const addCustomIssue = () => {
    if (newIssue.trim()) {
      addIssue(newIssue.trim())
      setNewIssue("")
    }
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>Performance Feedback</CardTitle>
          <p className="text-sm text-muted-foreground">
            Provide feedback on schedule execution to improve AI optimization
          </p>
        </CardHeader>
        <CardContent className="space-y-6">
          {success && (
            <Alert className="border-green-200 bg-green-50">
              <CheckCircle className="h-4 w-4 text-green-600" />
              <AlertDescription className="text-green-800">
                Feedback submitted successfully! The AI will use this data to improve future schedules.
              </AlertDescription>
            </Alert>
          )}

          {error && (
            <Alert className="border-red-200 bg-red-50">
              <AlertTriangle className="h-4 w-4 text-red-600" />
              <AlertDescription className="text-red-800">Error: {error}</AlertDescription>
            </Alert>
          )}

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label htmlFor="schedule-id">Schedule ID</Label>
              <Input
                id="schedule-id"
                value={feedback.schedule_id}
                onChange={(e) => setFeedback({ ...feedback, schedule_id: e.target.value })}
                placeholder="Enter schedule ID"
              />
            </div>
            <div>
              <Label htmlFor="execution-date">Execution Date</Label>
              <Input
                id="execution-date"
                type="date"
                value={feedback.execution_date}
                onChange={(e) => setFeedback({ ...feedback, execution_date: e.target.value })}
              />
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <Label>Overall Performance Score: {feedback.performance_score.toFixed(2)}</Label>
              <Slider
                value={[feedback.performance_score]}
                onValueChange={(value) => setFeedback({ ...feedback, performance_score: value[0] })}
                max={1}
                min={0}
                step={0.01}
                className="mt-2"
              />
              <div className="flex justify-between text-xs text-muted-foreground mt-1">
                <span>Poor (0.0)</span>
                <span>Excellent (1.0)</span>
              </div>
            </div>

            <div>
              <Label>Stabling Efficiency: {feedback.stabling_efficiency.toFixed(2)}</Label>
              <Slider
                value={[feedback.stabling_efficiency]}
                onValueChange={(value) => setFeedback({ ...feedback, stabling_efficiency: value[0] })}
                max={1}
                min={0}
                step={0.01}
                className="mt-2"
              />
            </div>
          </div>

          <div>
            <Label>Issues Encountered</Label>
            <div className="mt-2 space-y-2">
              <div className="grid grid-cols-2 md:grid-cols-3 gap-2">
                {commonIssues.map((issue) => (
                  <div key={issue} className="flex items-center space-x-2">
                    <Checkbox
                      id={issue}
                      checked={feedback.issues_encountered.includes(issue)}
                      onCheckedChange={(checked) => {
                        if (checked) {
                          addIssue(issue)
                        } else {
                          removeIssue(issue)
                        }
                      }}
                    />
                    <Label htmlFor={issue} className="text-sm">
                      {issue}
                    </Label>
                  </div>
                ))}
              </div>

              <div className="flex gap-2">
                <Input
                  placeholder="Add custom issue..."
                  value={newIssue}
                  onChange={(e) => setNewIssue(e.target.value)}
                  onKeyPress={(e) => e.key === "Enter" && addCustomIssue()}
                />
                <Button onClick={addCustomIssue} variant="outline" size="sm">
                  Add
                </Button>
              </div>

              {feedback.issues_encountered.length > 0 && (
                <div className="flex flex-wrap gap-2 mt-2">
                  {feedback.issues_encountered.map((issue) => (
                    <Badge
                      key={issue}
                      variant="secondary"
                      className="cursor-pointer"
                      onClick={() => removeIssue(issue)}
                    >
                      {issue} ×
                    </Badge>
                  ))}
                </div>
              )}
            </div>
          </div>

          <Button onClick={submitFeedback} disabled={loading || !feedback.schedule_id} className="w-full">
            {loading ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Send className="h-4 w-4 mr-2" />}
            Submit Feedback
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}
