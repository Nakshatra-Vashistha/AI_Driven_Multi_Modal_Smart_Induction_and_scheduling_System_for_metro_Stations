"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { Progress } from "@/components/ui/progress"
import { Button } from "@/components/ui/button"
import { Separator } from "@/components/ui/separator"
import { Label } from "@/components/ui/label"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Skeleton } from "@/components/ui/skeleton"
import { Slider } from "@/components/ui/slider"
import { Switch } from "@/components/ui/switch"
import { useToast } from "@/hooks/use-toast"
import { useTheme } from "next-themes"
import {
  Train,
  Activity,
  Wrench,
  CheckCircle,
  AlertTriangle,
  MapPin,
  Zap,
  Brain,
  BarChart3,
  Settings,
  RefreshCw,
  Play,
  Loader2,
  TrendingUp,
  Bell,
  Sun,
  Moon,
  Monitor,
  ChevronDown,
  ChevronUp,
  Download,
  Users,
  Clock,
  Gauge,
} from "lucide-react"
import { ScenarioSimulator } from "./scenario-simulator"
import { FeedbackPanel } from "./feedback-panel"
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from "@/components/ui/dropdown-menu"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"

interface ScheduledTrain {
  rank: number
  train_id: string
  utility_score: number
  bid_value: number
  stabling_bay: number
  stabling_position: string
  shunting_complexity: number
  reasoning: string
}

interface TrainStatus {
  train_id: string
  reasons: string[]
  urgency?: number
  cleaning_type?: string
  cleaning_priority?: string
}

interface ApiResponse {
  success: boolean
  message: string
  trains_needed: number
  trains_available: number
  optimization_score: number
  strategic_weights: Record<string, number>
  llm_explanation?: string
  stabling_instructions?: string
  final_schedule: ScheduledTrain[]
  train_categories: {
    eligible: TrainStatus[]
    cleaning_required: TrainStatus[]
    unfit: TrainStatus[]
  }
  stabling_analysis?: {
    total_shunting_complexity: number
    average_complexity: number
    efficiency_score: number
  }
}

interface ScheduleConfig {
  trains_needed: number
  available_cleaning_bays: number
  available_cleaning_staff: number
  available_stabling_bays: number
  optimization_steps: number
  use_llm_strategy: boolean
  use_llm_explanation: boolean
}

export function MetroDashboard() {
  const [apiData, setApiData] = useState<ApiResponse | null>(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [config, setConfig] = useState<ScheduleConfig>({
    trains_needed: 8,
    available_cleaning_bays: 3,
    available_cleaning_staff: 5,
    available_stabling_bays: 8,
    optimization_steps: 50,
    use_llm_strategy: true,
    use_llm_explanation: true,
  })
  const [lastUpdated, setLastUpdated] = useState<Date>(new Date())
  const [isLLMInsightsOpen, setIsLLMInsightsOpen] = useState(true)
  const [notifications] = useState([
    { id: 1, type: "info", message: "System optimization completed", time: "2 min ago" },
    { id: 2, type: "warning", message: "Train KM003 requires cleaning", time: "5 min ago" },
    { id: 3, type: "success", message: "Fleet health improved to 97%", time: "10 min ago" },
  ])

  const { toast } = useToast()
  const { theme, setTheme } = useTheme()

  const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

  const fetchSchedule = async () => {
  setLoading(true)
  setError(null)

  try {
    // Fix: Update endpoint from /schedule to /api/v1/schedule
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

      const data: ApiResponse = await response.json()
      setApiData(data)
      setLastUpdated(new Date())

      toast({
        title: "Schedule Updated",
        description: "AI optimization completed successfully",
      })
    } catch (err) {
  const errorMessage = err instanceof Error ? err.message : "Failed to fetch schedule"
  setError(errorMessage)
  // Fix: Clear loading state immediately on error
  setLoading(false)

  toast({
    title: "Connection Error",
    description: errorMessage,
    variant: "destructive",
  })

  console.error("API Error:", err)
} finally {
  setLoading(false)
}
  }
  useEffect(() => {
  // No automatic fetching - only manual via Generate button
  // Removed the interval to prevent duplicate calls
}, [])

  const currentTime = new Date().toLocaleTimeString("en-US", {
    hour12: true,
    hour: "2-digit",
    minute: "2-digit",
  })
  const currentDate = new Date().toLocaleDateString("en-US", {
    month: "2-digit",
    day: "2-digit",
    year: "numeric",
  })

  const fleetMetrics = {
    totalFleet: 25,
    operational: apiData?.trains_available || 16,
    maintenance: apiData?.train_categories.cleaning_required.length || 3,
    fleetHealth: apiData ? Math.round(apiData.optimization_score * 100) : 97,
  }

  const LoadingSkeleton = () => (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {[...Array(4)].map((_, i) => (
          <Card key={i}>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div className="space-y-2">
                  <Skeleton className="h-4 w-20" />
                  <Skeleton className="h-8 w-16" />
                </div>
                <Skeleton className="h-8 w-8 rounded" />
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
      <Card>
        <CardHeader>
          <Skeleton className="h-6 w-64" />
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="space-y-4">
                <Skeleton className="h-4 w-32" />
                <Skeleton className="h-8 w-20" />
                <Skeleton className="h-2 w-full" />
              </div>
            ))}
          </div>
        </CardContent>
      </Card>
    </div>
  )

  if (loading && !apiData) {
  return (
    <div className="min-h-screen bg-background p-6">
      <div className="flex items-center justify-between mb-8">
        <div>
          <Skeleton className="h-10 w-96 mb-2" />
          <Skeleton className="h-5 w-64" />
        </div>
        <Skeleton className="h-10 w-32" />
      </div>
      <LoadingSkeleton />
    </div>
  )
}

// Add error display
if (error && !loading) {
  return (
    <div className="min-h-screen bg-background p-6">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-bold text-foreground">Kochi Metro Fleet Optimization Hub</h1>
          <p className="text-sm text-muted-foreground">AI-Powered Real-time Scheduling & Predictive Analytics</p>
        </div>
        <Button variant="outline" size="sm" onClick={fetchSchedule}>
          <RefreshCw className="h-4 w-4 mr-2" />
          Retry
        </Button>
      </div>
      
      <Card className="border-destructive">
        <CardHeader>
          <CardTitle className="text-destructive flex items-center gap-2">
            <AlertTriangle className="h-5 w-5" />
            Connection Error
          </CardTitle>
        </CardHeader>
        <CardContent>
          <p className="text-muted-foreground mb-4">{error}</p>
          <Button onClick={fetchSchedule}>
            <RefreshCw className="h-4 w-4 mr-2" />
            Retry Connection
          </Button>
        </CardContent>
      </Card>
    </div>
  )
}

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-50 bg-background/95 backdrop-blur supports-[backdrop-filter]:bg-background/60 border-b">
        <div className="container mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              {/* Logo placeholder */}
              <div className="w-10 h-10 bg-primary rounded-lg flex items-center justify-center">
                <Train className="h-6 w-6 text-primary-foreground" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-foreground">Kochi Metro Fleet Optimization Hub</h1>
                <p className="text-sm text-muted-foreground flex items-center gap-2">
                  <Activity className="h-3 w-3 text-green-500" />
                  AI-Powered Real-time Scheduling & Predictive Analytics
                  <Badge variant="secondary" className="ml-2">
                    {loading ? "Updating..." : "Live"}
                  </Badge>
                </p>
              </div>
            </div>

            <div className="flex items-center gap-4">
              {/* Notifications */}
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="outline" size="sm" className="relative bg-transparent">
                    <Bell className="h-4 w-4" />
                    {notifications.length > 0 && (
                      <span className="absolute -top-1 -right-1 h-3 w-3 bg-red-500 rounded-full text-xs" />
                    )}
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end" className="w-80">
                  {notifications.map((notif) => (
                    <DropdownMenuItem key={notif.id} className="flex items-start gap-3 p-3">
                      <div
                        className={`w-2 h-2 rounded-full mt-2 ${
                          notif.type === "success"
                            ? "bg-green-500"
                            : notif.type === "warning"
                              ? "bg-yellow-500"
                              : "bg-blue-500"
                        }`}
                      />
                      <div className="flex-1">
                        <p className="text-sm text-foreground">{notif.message}</p>
                        <p className="text-xs text-foreground/70">{notif.time}</p>
                      </div>
                    </DropdownMenuItem>
                  ))}
                </DropdownMenuContent>
              </DropdownMenu>

              {/* Theme Switcher */}
              <DropdownMenu>
                <DropdownMenuTrigger asChild>
                  <Button variant="outline" size="sm">
                    <Sun className="h-4 w-4 rotate-0 scale-100 transition-all dark:-rotate-90 dark:scale-0" />
                    <Moon className="absolute h-4 w-4 rotate-90 scale-0 transition-all dark:rotate-0 dark:scale-100" />
                    <span className="sr-only">Toggle theme</span>
                  </Button>
                </DropdownMenuTrigger>
                <DropdownMenuContent align="end">
                  <DropdownMenuItem onClick={() => setTheme("light")}>
                    <Sun className="mr-2 h-4 w-4" />
                    Light
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={() => setTheme("dark")}>
                    <Moon className="mr-2 h-4 w-4" />
                    Dark
                  </DropdownMenuItem>
                  <DropdownMenuItem onClick={() => setTheme("system")}>
                    <Monitor className="mr-2 h-4 w-4" />
                    System
                  </DropdownMenuItem>
                </DropdownMenuContent>
              </DropdownMenu>

              <Button variant="outline" size="sm" onClick={fetchSchedule} disabled={loading}>
                {loading ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <RefreshCw className="h-4 w-4 mr-2" />}
                Refresh
              </Button>

              <div className="text-right text-sm">
                <div className="font-mono text-foreground">{currentTime}</div>
                <div className="text-foreground/70 text-xs">Updated: {lastUpdated.toLocaleTimeString()}</div>
              </div>
            </div>
          </div>
        </div>
      </header>

      <main className="container mx-auto px-6 py-6">
        <Tabs defaultValue="dashboard" className="space-y-6">
          <div className="sticky top-20 z-40 bg-background/95 backdrop-blur -mx-6 px-6 py-2 border-b">
            <TabsList className="grid w-full grid-cols-4 max-w-md">
              <TabsTrigger value="dashboard">Dashboard</TabsTrigger>
              <TabsTrigger value="scenarios">Scenarios</TabsTrigger>
              <TabsTrigger value="feedback">Feedback</TabsTrigger>
              <TabsTrigger value="analytics">Analytics</TabsTrigger>
            </TabsList>
          </div>

          <TabsContent value="dashboard" className="space-y-8">
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
              <Card className="hover:shadow-lg transition-shadow duration-200">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-muted-foreground">Total Fleet</p>
                      <p className="text-3xl font-bold text-foreground">{fleetMetrics.totalFleet}</p>
                    </div>
                    <div className="p-3 bg-secondary/10 rounded-full">
                      <Train className="h-6 w-6 text-secondary" />
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="hover:shadow-lg transition-shadow duration-200">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-muted-foreground">Operational</p>
                      <p className="text-3xl font-bold text-green-600">{fleetMetrics.operational}</p>
                    </div>
                    <div className="p-3 bg-green-100 dark:bg-green-900/20 rounded-full">
                      <CheckCircle className="h-6 w-6 text-green-600" />
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="hover:shadow-lg transition-shadow duration-200">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-muted-foreground">Maintenance</p>
                      <p className="text-3xl font-bold text-orange-500">{fleetMetrics.maintenance}</p>
                    </div>
                    <div className="p-3 bg-orange-100 dark:bg-orange-900/20 rounded-full">
                      <Wrench className="h-6 w-6 text-orange-500" />
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="hover:shadow-lg transition-shadow duration-200">
                <CardContent className="p-6">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-sm text-muted-foreground">Fleet Health</p>
                      <p className="text-3xl font-bold text-green-600">{fleetMetrics.fleetHealth}%</p>
                      <p className="text-xs text-muted-foreground">All systems nominal</p>
                    </div>
                    <div className="p-3 bg-green-100 dark:bg-green-900/20 rounded-full">
                      <Gauge className="h-6 w-6 text-green-600" />
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>

            <Card className="shadow-lg">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Brain className="h-5 w-5 text-secondary" />
                  AI Optimization Results & Strategic Intelligence
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
                  <div className="space-y-4">
                    <div>
                      <p className="text-sm text-muted-foreground">Optimization Score</p>
                      <p className="text-3xl font-bold text-green-600">
                        {apiData ? Math.round(apiData.optimization_score * 100) : 100}%
                      </p>
                      <Progress value={apiData ? apiData.optimization_score * 100 : 100} className="mt-2" />
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-muted-foreground">Scheduled</p>
                        <p className="text-xl font-semibold">{apiData?.trains_needed || config.trains_needed}</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Available</p>
                        <p className="text-xl font-semibold">{apiData?.trains_available || 25}</p>
                      </div>
                    </div>
                  </div>

                  <div className="space-y-4">
                    <div>
                      <p className="text-sm text-muted-foreground">Efficiency Score</p>
                      <p className="text-2xl font-bold text-blue-600">
                        {apiData?.stabling_analysis ? Math.round(apiData.stabling_analysis.efficiency_score * 100) : 85}
                        %
                      </p>
                    </div>
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <p className="text-sm text-muted-foreground">Avg Complexity</p>
                        <p className="text-lg font-semibold">
                          {apiData?.stabling_analysis?.average_complexity?.toFixed(2) || "3.49"}
                        </p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Total Complexity</p>
                        <p className="text-lg font-semibold">
                          {apiData?.stabling_analysis?.total_shunting_complexity?.toFixed(1) || "27.9"}
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="space-y-4">
                    <div>
                      <p className="text-sm text-muted-foreground">Processing Status</p>
                      <Badge variant={apiData?.success ? "default" : "secondary"} className="mb-2">
                        {loading ? "Processing..." : apiData?.success ? "Optimized" : "Standby"}
                      </Badge>
                    </div>
                    <div>
                      <p className="text-sm text-muted-foreground">Last Updated</p>
                      <p className="text-sm font-medium">{lastUpdated.toLocaleTimeString()}</p>
                    </div>
                  </div>
                </div>

                <Collapsible open={isLLMInsightsOpen} onOpenChange={setIsLLMInsightsOpen}>
                  <CollapsibleTrigger asChild>
                    <Button variant="outline" className="w-full justify-between bg-transparent">
                      <div className="flex items-center gap-2">
                        <Zap className="h-4 w-4 text-secondary" />
                        LLM Strategic Analysis & Insights
                      </div>
                      {isLLMInsightsOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                    </Button>
                  </CollapsibleTrigger>
                  <CollapsibleContent className="mt-4">
                    <div className="bg-muted/30 p-6 rounded-lg border">
                      <div className="space-y-4">
                        <div>
                          <h4 className="font-semibold mb-2 flex items-center gap-2">
                            <Brain className="h-4 w-4 text-secondary" />
                            AI Strategic Recommendations
                          </h4>
                          <div className="text-sm text-muted-foreground leading-relaxed bg-background/50 p-4 rounded border">
                            {apiData?.llm_explanation ||
                              "AI optimization engine is ready. Generate a schedule to receive intelligent insights, strategic recommendations, and operational guidance tailored to your current fleet configuration and operational requirements."}
                          </div>
                        </div>

                        {apiData?.stabling_instructions && (
                          <div>
                            <h4 className="font-semibold mb-2 flex items-center gap-2">
                              <MapPin className="h-4 w-4 text-secondary" />
                              Stabling Instructions
                            </h4>
                            <div className="text-sm bg-background/50 p-4 rounded border">
                              {apiData.stabling_instructions}
                            </div>
                          </div>
                        )}

                        {apiData?.strategic_weights && (
                          <div>
                            <h4 className="font-semibold mb-2">Strategic Weight Distribution</h4>
                            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                              {Object.entries(apiData.strategic_weights).map(([key, value]) => (
                                <div key={key} className="text-center">
                                  <p className="text-xs text-muted-foreground capitalize">{key.replace("_", " ")}</p>
                                  <p className="text-lg font-semibold">{(value * 100).toFixed(0)}%</p>
                                  <Progress value={value * 100} className="mt-1" />
                                </div>
                              ))}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  </CollapsibleContent>
                </Collapsible>
              </CardContent>
            </Card>

            <Card className="shadow-lg">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Settings className="h-5 w-5" />
                  Schedule Configuration & Parameters
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-6">
                  <div className="space-y-3">
                    <Label htmlFor="trains-needed">Trains Needed: {config.trains_needed}</Label>
                    <Slider
                      id="trains-needed"
                      min={1}
                      max={25}
                      step={1}
                      value={[config.trains_needed]}
                      onValueChange={(value) => setConfig({ ...config, trains_needed: value[0] })}
                      className="w-full"
                    />
                  </div>

                  <div className="space-y-3">
                    <Label htmlFor="cleaning-bays">Cleaning Bays: {config.available_cleaning_bays}</Label>
                    <Slider
                      id="cleaning-bays"
                      min={0}
                      max={10}
                      step={1}
                      value={[config.available_cleaning_bays]}
                      onValueChange={(value) => setConfig({ ...config, available_cleaning_bays: value[0] })}
                      className="w-full"
                    />
                  </div>

                  <div className="space-y-3">
                    <Label htmlFor="cleaning-staff">Cleaning Staff: {config.available_cleaning_staff}</Label>
                    <Slider
                      id="cleaning-staff"
                      min={0}
                      max={20}
                      step={1}
                      value={[config.available_cleaning_staff]}
                      onValueChange={(value) => setConfig({ ...config, available_cleaning_staff: value[0] })}
                      className="w-full"
                    />
                  </div>

                  <div className="space-y-3">
                    <Label htmlFor="stabling-bays">Stabling Bays: {config.available_stabling_bays}</Label>
                    <Slider
                      id="stabling-bays"
                      min={1}
                      max={20}
                      step={1}
                      value={[config.available_stabling_bays]}
                      onValueChange={(value) => setConfig({ ...config, available_stabling_bays: value[0] })}
                      className="w-full"
                    />
                  </div>

                  <div className="space-y-3">
                    <Label htmlFor="optimization-steps">Optimization Steps: {config.optimization_steps}</Label>
                    <Slider
                      id="optimization-steps"
                      min={10}
                      max={200}
                      step={10}
                      value={[config.optimization_steps]}
                      onValueChange={(value) => setConfig({ ...config, optimization_steps: value[0] })}
                      className="w-full"
                    />
                  </div>

                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <Label htmlFor="llm-strategy">LLM Strategy</Label>
                      <Switch
                        id="llm-strategy"
                        checked={config.use_llm_strategy}
                        onCheckedChange={(checked) => setConfig({ ...config, use_llm_strategy: checked })}
                      />
                    </div>
                    <div className="flex items-center justify-between">
                      <Label htmlFor="llm-explanation">LLM Explanation</Label>
                      <Switch
                        id="llm-explanation"
                        checked={config.use_llm_explanation}
                        onCheckedChange={(checked) => setConfig({ ...config, use_llm_explanation: checked })}
                      />
                    </div>
                  </div>
                </div>

                <div className="flex gap-4">
                  <Button onClick={fetchSchedule} disabled={loading} className="flex-1 md:flex-none">
                    {loading ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <Play className="h-4 w-4 mr-2" />}
                    Generate Optimized Schedule
                  </Button>
                  <Button variant="outline" className="flex items-center gap-2 bg-transparent">
                    <Download className="h-4 w-4" />
                    Export Report
                  </Button>
                </div>
              </CardContent>
            </Card>

            {/* Fleet Health Overview */}
            <Card className="mb-8">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BarChart3 className="h-5 w-5" />
                  Fleet Health Overview
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
                  <div>
                    <h4 className="font-semibold mb-4">Risk Distribution</h4>
                    <div className="space-y-3">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <div className="w-3 h-3 rounded-full bg-green-500"></div>
                          <span className="text-sm">Low Risk</span>
                        </div>
                        <span className="font-semibold">25</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <div className="w-3 h-3 rounded-full bg-yellow-500"></div>
                          <span className="text-sm">Medium Risk</span>
                        </div>
                        <span className="font-semibold">0</span>
                      </div>
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <div className="w-3 h-3 rounded-full bg-red-500"></div>
                          <span className="text-sm">High Risk</span>
                        </div>
                        <span className="font-semibold">0</span>
                      </div>
                    </div>
                  </div>

                  <div>
                    <h4 className="font-semibold mb-4">Predictive Insights</h4>
                    <div className="space-y-3">
                      <div>
                        <p className="text-sm text-muted-foreground">Avg Risk Score</p>
                        <p className="text-2xl font-bold text-green-600">3%</p>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Fleet Health Score</p>
                        <div className="flex items-center gap-2">
                          <Progress value={97} className="flex-1" />
                          <span className="text-sm font-semibold">97%</span>
                        </div>
                      </div>
                    </div>
                  </div>

                  <div>
                    <h4 className="font-semibold mb-4">Immediate Actions</h4>
                    <div className="flex items-center gap-2 text-green-600">
                      <CheckCircle className="h-4 w-4" />
                      <span className="text-sm">No critical maintenance required</span>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Scheduled Trains */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
              {(apiData?.final_schedule || []).slice(0, 3).map((train, index) => (
                <Card key={train.train_id}>
                  <CardHeader className="pb-3">
                    <div className="flex items-center justify-between">
                      <CardTitle className="text-lg">Trainset {train.train_id}</CardTitle>
                      <Badge variant="secondary" className="bg-green-100 text-green-800">
                        Operational
                      </Badge>
                    </div>
                    <p className="text-sm text-muted-foreground">{train.train_id}</p>
                    <Badge variant="outline" className="w-fit text-orange-600 border-orange-200">
                      RANK #{train.rank}
                    </Badge>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    <div className="flex items-center gap-2 text-sm">
                      <MapPin className="h-4 w-4 text-muted-foreground" />
                      <span>
                        Bay {train.stabling_bay} - {train.stabling_position} position
                      </span>
                    </div>

                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-sm text-muted-foreground">Utility Score</span>
                        <span className="text-sm font-semibold">{Math.round(train.utility_score * 100)}%</span>
                      </div>
                      <Progress value={train.utility_score * 100} />
                    </div>

                    <div className="grid grid-cols-2 gap-4 text-sm">
                      <div>
                        <p className="text-muted-foreground">Bid Value</p>
                        <p className="font-semibold">{train.bid_value}</p>
                      </div>
                      <div>
                        <p className="text-muted-foreground">Complexity</p>
                        <p className="font-semibold">{train.shunting_complexity.toFixed(1)}</p>
                      </div>
                    </div>

                    <Separator />

                    <div className="text-xs text-muted-foreground">
                      <p>{train.reasoning}</p>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>

            {/* Train Categories */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <CheckCircle className="h-5 w-5 text-green-600" />
                    Eligible Trains ({apiData?.train_categories.eligible.length || 0})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    <div className="space-y-2 max-h-80 overflow-y-auto">
                      {(apiData?.train_categories.eligible || []).map((train) => ( 
                        <div key={train.train_id} className="flex items-center justify-between p-2 bg-green-50 rounded">
                          <span className="text-sm font-medium">{train.train_id}</span>
                          <Badge variant="secondary" className="bg-green-100 text-green-800">
                            Ready
                          </Badge>
                        </div>
                      ))}
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <Wrench className="h-5 w-5 text-orange-500" />
                    Cleaning Required ({apiData?.train_categories.cleaning_required.length || 0})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    {(apiData?.train_categories.cleaning_required || []).map((train) => (
                      <div key={train.train_id} className="flex items-center justify-between p-2 bg-orange-50 rounded">
                        <div>
                          <span className="text-sm font-medium">{train.train_id}</span>
                          <p className="text-xs text-muted-foreground">{train.cleaning_type || "Routine"}</p>
                        </div>
                        <Badge variant="outline" className="text-orange-600 border-orange-200">
                          {train.cleaning_priority || "Medium"}
                        </Badge>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="text-lg flex items-center gap-2">
                    <AlertTriangle className="h-5 w-5 text-red-500" />
                    Unfit Trains ({apiData?.train_categories.unfit.length || 0})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    {(apiData?.train_categories.unfit || []).slice(0, 4).map((train) => (
                      <div key={train.train_id} className="p-2 bg-red-50 rounded">
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-sm font-medium">{train.train_id}</span>
                          <Badge variant="destructive">Unfit</Badge>
                        </div>
                        <div className="space-y-1">
                          {train.reasons.map((reason, idx) => (
                            <p key={idx} className="text-xs text-red-600">
                              • {reason}
                            </p>
                          ))}
                        </div>
                      </div>
                    ))}
                    {(apiData?.train_categories.unfit.length || 0) > 4 && (
                      <p className="text-xs text-muted-foreground text-center pt-2">
                        +{(apiData?.train_categories.unfit.length || 0) - 4} more trains
                      </p>
                    )}
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          <TabsContent value="scenarios">
            <ScenarioSimulator />
          </TabsContent>

          <TabsContent value="feedback">
            <FeedbackPanel />
          </TabsContent>

          <TabsContent value="analytics">
            <Card className="shadow-lg">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <TrendingUp className="h-5 w-5" />
                  Performance Analytics & Insights
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <Card>
                    <CardContent className="p-4">
                      <div className="flex items-center gap-2 mb-2">
                        <Clock className="h-4 w-4 text-muted-foreground" />
                        <span className="text-sm font-medium">Avg Response Time</span>
                      </div>
                      <p className="text-2xl font-bold">2.3s</p>
                    </CardContent>
                  </Card>
                  <Card>
                    <CardContent className="p-4">
                      <div className="flex items-center gap-2 mb-2">
                        <Users className="h-4 w-4 text-muted-foreground" />
                        <span className="text-sm font-medium">Daily Passengers</span>
                      </div>
                      <p className="text-2xl font-bold">125K</p>
                    </CardContent>
                  </Card>
                  <Card>
                    <CardContent className="p-4">
                      <div className="flex items-center gap-2 mb-2">
                        <Gauge className="h-4 w-4 text-muted-foreground" />
                        <span className="text-sm font-medium">System Uptime</span>
                      </div>
                      <p className="text-2xl font-bold">99.8%</p>
                    </CardContent>
                  </Card>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>

      <footer className="border-t bg-muted/30 mt-12">
        <div className="container mx-auto px-6 py-8">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center">
                  <Train className="h-5 w-5 text-primary-foreground" />
                </div>
                <span className="font-semibold">Kochi Metro Fleet Optimization</span>
              </div>
              <p className="text-sm text-muted-foreground leading-relaxed">
                AI-powered fleet optimization hub leveraging real-time scheduling, intelligent resource allocation, and
                predictive maintenance analytics to improve operational efficiency for Kochi Metro.
              </p>
            </div>

            <div>
              <h4 className="font-semibold mb-4">Quick Navigation</h4>
              <div className="space-y-2 text-sm">
                <button className="block text-muted-foreground hover:text-foreground transition-colors">
                  Dashboard
                </button>
                <button className="block text-muted-foreground hover:text-foreground transition-colors">
                  Scenarios
                </button>
                <button className="block text-muted-foreground hover:text-foreground transition-colors">
                  Feedback
                </button>
                <button className="block text-muted-foreground hover:text-foreground transition-colors">
                  Analytics
                </button>
              </div>
            </div>

            <div>
              <h4 className="font-semibold mb-4">Project Info</h4>
              <p className="text-sm text-muted-foreground mb-2">
                Built as part of the Smart India Hackathon 2025 – promoting sustainable urban transport solutions.
              </p>
              <p className="text-sm text-muted-foreground">
                Kochi Metro serves over 100,000 daily passengers and is India's first metro with solar-powered
                operations.
              </p>
            </div>
          </div>

          <Separator className="my-6" />

          <div className="flex flex-col md:flex-row justify-between items-center text-sm text-muted-foreground">
            <p>© 2025 Kochi Metro Fleet Optimization | Developed by Team RailSync | Smart India Hackathon</p>
            <p>Version 1.0.0 | Last Updated: {lastUpdated.toLocaleDateString()}</p>
          </div>
        </div>
      </footer>
    </div>
  )
}
