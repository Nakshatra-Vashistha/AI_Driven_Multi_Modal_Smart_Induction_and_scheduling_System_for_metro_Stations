"use client"

import { useState } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Badge } from "@/components/ui/badge"
import { Alert, AlertDescription } from "@/components/ui/alert"
import { Separator } from "@/components/ui/separator"
import { Play, Loader2, TrendingUp, TrendingDown, Minus, AlertTriangle } from "lucide-react"
import { MetroAPI } from "@/lib/api"

interface ScenarioConfig {
  base_date: string
  modifications: {
    train_modifications: Array<{
      train_id: string
      changes: Record<string, any>
    }>
    add_trains: Array<Record<string, any>>
    remove_trains: string[]
    constraint_changes: Record<string, any>
  }
  constraints: {
    trains_needed: number
    available_cleaning_bays: number
    available_cleaning_staff: number
    available_stabling_bays: number
  }
  weights: Record<string, number>
  optimization_steps: number
}

interface SimulationResult {
  scenario_id: string
  success: boolean
  processing_time: number
  optimization_score: number
  schedule_quality: number
  comparison_metrics: {
    score_difference: number
    schedule_changes: {
      added_trains: string[]
      removed_trains: string[]
      common_trains: string[]
      change_percentage: number
    }
    resource_utilization: Record<string, number>
    impact_analysis: {
      absolute_impact: number
      relative_impact: number
      significance: string
    }
  }
  recommendations: string[]
  schedule_summary: {
    total_trains: number
    branding_trains: number
    maintenance_required: number
    cleaning_required: number
    average_utility: number
  }
}

export function ScenarioSimulator() {
  const [config, setConfig] = useState<ScenarioConfig>({
    base_date: new Date().toISOString().split("T")[0],
    modifications: {
      train_modifications: [],
      add_trains: [],
      remove_trains: [],
      constraint_changes: {},
    },
    constraints: {
      trains_needed: 8,
      available_cleaning_bays: 3,
      available_cleaning_staff: 5,
      available_stabling_bays: 8,
    },
    weights: {
      branding: 1.0,
      mileage_balance: 0.5,
      shunting_complexity: -1.0,
      maintenance_urgency: -1.0,
    },
    optimization_steps: 50,
  })

  const [result, setResult] = useState<SimulationResult | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const runSimulation = async () => {
    setLoading(true)
    setError(null)

    try {
      const response = await MetroAPI.runSimulation(config)
      setResult(response.results)
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed")
    } finally {
      setLoading(false)
    }
  }

  const getImpactIcon = (impact: number) => {
    if (impact > 0.1) return <TrendingUp className="h-4 w-4 text-green-600" />
    if (impact < -0.1) return <TrendingDown className="h-4 w-4 text-red-600" />
    return <Minus className="h-4 w-4 text-gray-600" />
  }

  const getSignificanceBadge = (significance: string) => {
    const variants = {
      high: "destructive",
      medium: "default",
      low: "secondary",
    } as const

    return (
      <Badge variant={variants[significance as keyof typeof variants] || "secondary"}>
        {significance.toUpperCase()}
      </Badge>
    )
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle>What-If Scenario Analysis</CardTitle>
        </CardHeader>
        <CardContent className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <Label htmlFor="base-date">Base Date</Label>
              <Input
                id="base-date"
                type="date"
                value={config.base_date}
                onChange={(e) => setConfig({ ...config, base_date: e.target.value })}
              />
            </div>
            <div>
              <Label htmlFor="optimization-steps">Optimization Steps</Label>
              <Input
                id="optimization-steps"
                type="number"
                value={config.optimization_steps}
                onChange={(e) => setConfig({ ...config, optimization_steps: Number.parseInt(e.target.value) || 50 })}
                min="10"
                max="200"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div>
              <Label>Trains Needed</Label>
              <Input
                type="number"
                value={config.constraints.trains_needed}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    constraints: { ...config.constraints, trains_needed: Number.parseInt(e.target.value) || 8 },
                  })
                }
                min="1"
                max="25"
              />
            </div>
            <div>
              <Label>Cleaning Bays</Label>
              <Input
                type="number"
                value={config.constraints.available_cleaning_bays}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    constraints: {
                      ...config.constraints,
                      available_cleaning_bays: Number.parseInt(e.target.value) || 3,
                    },
                  })
                }
                min="0"
                max="10"
              />
            </div>
            <div>
              <Label>Cleaning Staff</Label>
              <Input
                type="number"
                value={config.constraints.available_cleaning_staff}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    constraints: {
                      ...config.constraints,
                      available_cleaning_staff: Number.parseInt(e.target.value) || 5,
                    },
                  })
                }
                min="0"
                max="20"
              />
            </div>
            <div>
              <Label>Stabling Bays</Label>
              <Input
                type="number"
                value={config.constraints.available_stabling_bays}
                onChange={(e) =>
                  setConfig({
                    ...config,
                    constraints: {
                      ...config.constraints,
                      available_stabling_bays: Number.parseInt(e.target.value) || 8,
                    },
                  })
                }
                min="1"
                max="20"
              />
            </div>
          </div>

          <Button onClick={runSimulation} disabled={loading} className="w-full">
            {loading ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Play className="h-4 w-4 mr-2" />}
            Run Scenario Simulation
          </Button>
        </CardContent>
      </Card>

      {error && (
        <Alert className="border-red-200 bg-red-50">
          <AlertTriangle className="h-4 w-4 text-red-600" />
          <AlertDescription className="text-red-800">Simulation Error: {error}</AlertDescription>
        </Alert>
      )}

      {result && (
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center justify-between">
                Simulation Results
                <Badge variant="outline">ID: {result.scenario_id}</Badge>
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="space-y-3">
                  <div>
                    <p className="text-sm text-muted-foreground">Processing Time</p>
                    <p className="text-2xl font-bold">{result.processing_time}s</p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">Optimization Score</p>
                    <p className="text-2xl font-bold text-green-600">{Math.round(result.optimization_score * 100)}%</p>
                  </div>
                </div>

                <div className="space-y-3">
                  <div>
                    <p className="text-sm text-muted-foreground">Schedule Quality</p>
                    <p className="text-2xl font-bold">{result.schedule_quality.toFixed(2)}</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <p className="text-sm text-muted-foreground">Impact</p>
                    {getImpactIcon(result.comparison_metrics.impact_analysis.absolute_impact)}
                    <span className="font-semibold">
                      {result.comparison_metrics.impact_analysis.relative_impact.toFixed(1)}%
                    </span>
                    {getSignificanceBadge(result.comparison_metrics.impact_analysis.significance)}
                  </div>
                </div>

                <div className="space-y-3">
                  <div>
                    <p className="text-sm text-muted-foreground">Schedule Changes</p>
                    <p className="text-2xl font-bold">
                      {result.comparison_metrics.schedule_changes.change_percentage.toFixed(1)}%
                    </p>
                  </div>
                  <div>
                    <p className="text-sm text-muted-foreground">Trains Scheduled</p>
                    <p className="text-lg font-semibold">{result.schedule_summary.total_trains}</p>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <Card>
              <CardHeader>
                <CardTitle>Schedule Summary</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex justify-between">
                  <span className="text-sm">Total Trains</span>
                  <span className="font-semibold">{result.schedule_summary.total_trains}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm">Branding Trains</span>
                  <span className="font-semibold">{result.schedule_summary.branding_trains}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm">Maintenance Required</span>
                  <span className="font-semibold">{result.schedule_summary.maintenance_required}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm">Cleaning Required</span>
                  <span className="font-semibold">{result.schedule_summary.cleaning_required}</span>
                </div>
                <Separator />
                <div className="flex justify-between">
                  <span className="text-sm">Average Utility</span>
                  <span className="font-semibold">{result.schedule_summary.average_utility.toFixed(3)}</span>
                </div>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Recommendations</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {result.recommendations.map((recommendation, index) => (
                    <div key={index} className="flex items-start gap-2 p-2 bg-muted/50 rounded">
                      <div className="w-2 h-2 rounded-full bg-blue-500 mt-2 flex-shrink-0" />
                      <p className="text-sm">{recommendation}</p>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      )}
    </div>
  )
}
