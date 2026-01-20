import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { projectsAPI, wizardAPI, outcomesAPI, strategicGoalsAPI, aiAPI, exportAPI, openPointsAPI } from '../lib/api';
import { cn, getValidationLabelColor } from '../lib/utils';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Badge } from '../components/ui/badge';
import { Progress } from '../components/ui/progress';
import { Skeleton } from '../components/ui/skeleton';
import { Separator } from '../components/ui/separator';
import { ScrollArea } from '../components/ui/scroll-area';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from '../components/ui/tooltip';
import { 
  ArrowLeft, 
  ArrowRight, 
  Save, 
  TreeDeciduous, 
  Sparkles, 
  Check, 
  AlertTriangle,
  XCircle,
  Plus,
  Trash2,
  Download,
  FileJson,
  Home,
  Loader2,
  CheckCircle2,
  RefreshCw,
  HelpCircle,
  FileText,
  Wand2,
  ShieldCheck,
  AlertCircle,
  Clock
} from 'lucide-react';
import { toast } from 'sonner';

const STEPS = [
  { key: 'A', label: 'Context', number: 1, hasAI: false },
  { key: 'B', label: 'Ambitie', number: 2, hasAI: true },
  { key: 'C', label: 'Outcomes', number: 3, hasAI: true },
  { key: 'D', label: 'Strategische Doelen', number: 4, hasAI: true },
  { key: 'I', label: 'Genereren', number: 5, hasAI: false },
  { key: 'J', label: 'Open Punten', number: 6, hasAI: false }
];

const STEP_HINTS = {
  B: { hint: "Beschrijf de langetermijnvisie zonder interventies te noemen.", example: "Onze ambitie is dat alle inwoners financieel zelfredzaam zijn en geen problematische schulden hebben..." },
  C: { hint: "Template: Voor [doelgroep] is [situatie] binnen [termijn] [meetbaar anders].", example: "Voor jongeren 18-27 jaar is de gemiddelde schuldenlast binnen 2 jaar gehalveerd." },
  D: { hint: "Max 5-7 doelen per outcome, hiërarchisch correct.", example: "Vroegsignalering van schulden verbeteren door samenwerking met ketenpartners." }
};

export default function WizardPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [currentStep, setCurrentStep] = useState(1);
  const [saving, setSaving] = useState(false);
  const [lastSaved, setLastSaved] = useState(null);
  
  // Step data
  const [ambitie, setAmbitie] = useState('');
  const [outcomes, setOutcomes] = useState([]);
  const [strategicGoals, setStrategicGoals] = useState({});
  const [newOutcome, setNewOutcome] = useState({ statement: '', doelgroep: '', termijn: '' });
  const [newGoal, setNewGoal] = useState({});
  const [openPoints, setOpenPoints] = useState([]);
  
  // AI state
  const [aiLoading, setAiLoading] = useState(false);
  const [coachFeedback, setCoachFeedback] = useState(null);
  const [validation, setValidation] = useState(null);
  const [activeAITab, setActiveAITab] = useState('coach');
  
  // Export state
  const [generatedDoc, setGeneratedDoc] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [exportReadiness, setExportReadiness] = useState(null);

  // Load project data
  useEffect(() => {
    loadProjectData();
  }, [projectId]);

  const loadProjectData = async () => {
    try {
      const [projectRes, wizardRes, outcomesRes, openPointsRes] = await Promise.all([
        projectsAPI.getOne(projectId),
        wizardAPI.getData(projectId),
        outcomesAPI.getByProject(projectId),
        openPointsAPI.getByProject(projectId)
      ]);
      
      setProject(projectRes.data);
      setCurrentStep(projectRes.data.current_step || 1);
      setOpenPoints(openPointsRes.data || []);
      
      if (wizardRes.data.steps?.ambitie?.data) {
        setAmbitie(wizardRes.data.steps.ambitie.data.tekst || '');
      }
      
      const loadedOutcomes = outcomesRes.data;
      setOutcomes(loadedOutcomes);
      
      const goalsMap = {};
      for (const outcome of loadedOutcomes) {
        try {
          const goalsRes = await strategicGoalsAPI.getByOutcome(outcome.id);
          goalsMap[outcome.id] = goalsRes.data;
        } catch (e) {
          goalsMap[outcome.id] = [];
        }
      }
      setStrategicGoals(goalsMap);
      
    } catch (error) {
      toast.error('Kon project niet laden');
      navigate('/dashboard');
    } finally {
      setLoading(false);
    }
  };

  // Autosave function
  const autosave = useCallback(async (stepKey, data) => {
    setSaving(true);
    try {
      await wizardAPI.save({
        project_id: projectId,
        step_key: stepKey,
        data
      });
      setLastSaved(new Date());
    } catch (error) {
      console.error('Autosave failed:', error);
    } finally {
      setSaving(false);
    }
  }, [projectId]);

  // Debounced autosave for ambitie
  useEffect(() => {
    if (!ambitie || loading) return;
    const timer = setTimeout(() => {
      autosave('ambitie', { tekst: ambitie });
    }, 1000);
    return () => clearTimeout(timer);
  }, [ambitie, autosave, loading]);

  // Update current step in backend
  const updateStep = async (step) => {
    setCurrentStep(step);
    setCoachFeedback(null);
    setValidation(null);
    try {
      await wizardAPI.updateStep(projectId, step);
    } catch (error) {
      console.error('Failed to update step:', error);
    }
  };

  // Get current step key
  const getCurrentStepKey = () => STEPS[currentStep - 1]?.key || 'A';

  // AI Coach
  const getAICoach = async () => {
    const stepKey = getCurrentStepKey();
    let content = '';
    
    if (stepKey === 'B') content = ambitie;
    else if (stepKey === 'C') content = JSON.stringify(outcomes);
    else if (stepKey === 'D') content = JSON.stringify({ outcomes, strategicGoals });
    
    if (!content || content === '[]' || content === '{}') {
      toast.error('Vul eerst content in voor coaching');
      return;
    }
    
    setAiLoading(true);
    setActiveAITab('coach');
    try {
      const response = await aiAPI.coach({
        project_id: projectId,
        step_key: stepKey,
        content,
        context: { project_titel: project?.titel, doelgroepen: project?.doelgroepen }
      });
      setCoachFeedback(response.data);
    } catch (error) {
      toast.error('AI Coach tijdelijk niet beschikbaar');
    } finally {
      setAiLoading(false);
    }
  };

  // AI Validation
  const getAIValidation = async () => {
    const stepKey = getCurrentStepKey();
    let content = '';
    
    if (stepKey === 'B') content = ambitie;
    else if (stepKey === 'C') content = JSON.stringify(outcomes);
    else if (stepKey === 'D') content = JSON.stringify({ outcomes, strategicGoals });
    
    if (!content || content === '[]' || content === '{}') {
      toast.error('Vul eerst content in voor validatie');
      return;
    }
    
    setAiLoading(true);
    setActiveAITab('validation');
    try {
      const response = await aiAPI.validate({
        project_id: projectId,
        step_key: stepKey,
        content,
        context: { project_titel: project?.titel, doelgroepen: project?.doelgroepen }
      });
      setValidation(response.data);
      
      // Reload project to get updated step_statuses
      const projectRes = await projectsAPI.getOne(projectId);
      setProject(projectRes.data);
      
      // Reload open points
      const opRes = await openPointsAPI.getByProject(projectId);
      setOpenPoints(opRes.data || []);
      
    } catch (error) {
      toast.error('AI Validator tijdelijk niet beschikbaar');
    } finally {
      setAiLoading(false);
    }
  };

  // Apply rewrite suggestion
  const applyRewrite = (suggestion) => {
    if (suggestion.field_path === 'ambitie' || getCurrentStepKey() === 'B') {
      setAmbitie(suggestion.suggested_text);
      toast.success('Herformulering toegepast');
    }
  };

  // Outcomes management
  const addOutcome = async () => {
    if (!newOutcome.statement || !newOutcome.doelgroep || !newOutcome.termijn) {
      toast.error('Vul alle velden in');
      return;
    }
    try {
      const response = await outcomesAPI.create({
        project_id: projectId,
        ...newOutcome
      });
      setOutcomes([...outcomes, response.data]);
      setStrategicGoals({ ...strategicGoals, [response.data.id]: [] });
      setNewOutcome({ statement: '', doelgroep: '', termijn: '' });
      toast.success('Outcome toegevoegd');
    } catch (error) {
      toast.error('Kon outcome niet toevoegen');
    }
  };

  const deleteOutcome = async (outcomeId) => {
    try {
      await outcomesAPI.delete(outcomeId);
      setOutcomes(outcomes.filter(o => o.id !== outcomeId));
      const newGoals = { ...strategicGoals };
      delete newGoals[outcomeId];
      setStrategicGoals(newGoals);
      toast.success('Outcome verwijderd');
    } catch (error) {
      toast.error('Kon outcome niet verwijderen');
    }
  };

  // Strategic goals management
  const addStrategicGoal = async (outcomeId) => {
    const statement = newGoal[outcomeId];
    if (!statement) {
      toast.error('Vul een doel in');
      return;
    }
    try {
      const response = await strategicGoalsAPI.create({
        outcome_id: outcomeId,
        statement
      });
      setStrategicGoals({
        ...strategicGoals,
        [outcomeId]: [...(strategicGoals[outcomeId] || []), response.data]
      });
      setNewGoal({ ...newGoal, [outcomeId]: '' });
      toast.success('Strategisch doel toegevoegd');
    } catch (error) {
      toast.error('Kon doel niet toevoegen');
    }
  };

  const deleteStrategicGoal = async (goalId, outcomeId) => {
    try {
      await strategicGoalsAPI.delete(goalId);
      setStrategicGoals({
        ...strategicGoals,
        [outcomeId]: strategicGoals[outcomeId].filter(g => g.id !== goalId)
      });
      toast.success('Strategisch doel verwijderd');
    } catch (error) {
      toast.error('Kon doel niet verwijderen');
    }
  };

  // Open Points management
  const updateOpenPoint = async (pointId, status, resolution) => {
    try {
      await openPointsAPI.update(pointId, { status, resolution_text: resolution });
      const opRes = await openPointsAPI.getByProject(projectId);
      setOpenPoints(opRes.data || []);
      toast.success('Open punt bijgewerkt');
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Kon open punt niet bijwerken');
    }
  };

  // Check export readiness
  const checkExportReadiness = async () => {
    try {
      const response = await exportAPI.checkReadiness(projectId);
      setExportReadiness(response.data);
      return response.data;
    } catch (error) {
      console.error('Readiness check failed:', error);
      return null;
    }
  };

  // Generate document
  const generateDocument = async () => {
    const readiness = await checkExportReadiness();
    if (readiness && !readiness.can_export) {
      toast.error('Export geblokkeerd. Los eerst alle blokkades en HIGH open punten op.');
      return;
    }
    
    setGenerating(true);
    try {
      const response = await aiAPI.generate(projectId);
      setGeneratedDoc(response.data);
      toast.success('Document gegenereerd!');
    } catch (error) {
      toast.error('Kon document niet genereren');
    } finally {
      setGenerating(false);
    }
  };

  // Export PDF
  const exportPdf = async () => {
    const readiness = await checkExportReadiness();
    if (readiness && !readiness.can_export) {
      toast.error('Export geblokkeerd. Los eerst alle blokkades en HIGH open punten op.');
      return;
    }
    
    try {
      const response = await exportAPI.pdf(projectId);
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `${project?.titel?.replace(/\s+/g, '_')}_beleidsdocument.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      toast.success('PDF gedownload');
    } catch (error) {
      toast.error('PDF export mislukt');
    }
  };

  // Export JSON
  const exportJson = async () => {
    try {
      const response = await exportAPI.json(projectId);
      const blob = new Blob([JSON.stringify(response.data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${project?.titel?.replace(/\s+/g, '_')}_export.json`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success('JSON gedownload');
    } catch (error) {
      toast.error('Export mislukt');
    }
  };

  // Navigation with validation
  const handleNext = async () => {
    const currentStepObj = STEPS[currentStep - 1];
    if (currentStepObj?.hasAI) {
      await getAIValidation();
    }
    if (currentStep < STEPS.length) {
      updateStep(currentStep + 1);
    }
  };

  // Get step status badge
  const getStepStatusBadge = (stepKey) => {
    const status = project?.step_statuses?.[stepKey];
    if (!status) return null;
    
    if (status === 'OK') return <CheckCircle2 className="w-4 h-4 text-emerald-600" />;
    if (status === 'WAARSCHUWING') return <AlertTriangle className="w-4 h-4 text-orange-500" />;
    if (status === 'BLOKKADE') return <XCircle className="w-4 h-4 text-red-500" />;
    return null;
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-sky-50 flex items-center justify-center">
        <div className="text-center">
          <Loader2 className="w-8 h-8 animate-spin text-blue-900 mx-auto mb-4" />
          <p className="text-slate-600">Project laden...</p>
        </div>
      </div>
    );
  }

  const currentStepObj = STEPS[currentStep - 1];

  return (
    <TooltipProvider>
      <div className="min-h-screen bg-sky-50">
        {/* Header */}
        <header className="bg-white border-b border-slate-200 sticky top-0 z-50">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between h-16">
              <div className="flex items-center gap-4">
                <Button 
                  variant="ghost" 
                  size="icon"
                  onClick={() => navigate('/dashboard')}
                  data-testid="back-to-dashboard"
                >
                  <Home className="w-5 h-5" />
                </Button>
                <div>
                  <h1 className="font-semibold text-slate-900 truncate max-w-xs sm:max-w-md">
                    {project?.titel}
                  </h1>
                  <div className="flex items-center gap-2 text-xs text-slate-500">
                    <Badge variant="outline" className="text-xs">{project?.domein}</Badge>
                    <span>{project?.periode}</span>
                  </div>
                </div>
              </div>
              
              <div className="flex items-center gap-3">
                {/* Autosave indicator */}
                <div className="hidden sm:flex items-center gap-2 text-sm text-slate-500">
                  {saving ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      <span>Opslaan...</span>
                    </>
                  ) : lastSaved ? (
                    <>
                      <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                      <span className="text-xs">
                        Laatst opgeslagen: {lastSaved.toLocaleTimeString('nl-NL', { hour: '2-digit', minute: '2-digit' })}
                      </span>
                    </>
                  ) : null}
                </div>
                
                <Button 
                  variant="outline"
                  onClick={exportJson}
                  data-testid="export-json-btn"
                >
                  <FileJson className="w-4 h-4 mr-2" />
                  JSON
                </Button>
                <Button 
                  variant="outline"
                  onClick={exportPdf}
                  data-testid="export-pdf-btn"
                >
                  <FileText className="w-4 h-4 mr-2" />
                  PDF
                </Button>
              </div>
            </div>
          </div>
        </header>

        {/* Progress bar with step indicators */}
        <div className="bg-white border-b border-slate-200 py-4">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between mb-3">
              {STEPS.map((step) => (
                <button
                  key={step.key}
                  onClick={() => updateStep(step.number)}
                  className={cn(
                    "flex items-center gap-2 text-sm font-medium transition-colors",
                    currentStep === step.number 
                      ? "text-blue-900" 
                      : currentStep > step.number 
                        ? "text-emerald-600"
                        : "text-slate-400"
                  )}
                  data-testid={`step-${step.number}-btn`}
                >
                  <div className={cn(
                    "w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold border-2 relative",
                    currentStep === step.number 
                      ? "border-blue-900 text-blue-900 bg-blue-50" 
                      : currentStep > step.number 
                        ? "border-emerald-600 bg-emerald-600 text-white"
                        : "border-slate-300 text-slate-400"
                  )}>
                    {currentStep > step.number ? <Check className="w-4 h-4" /> : step.number}
                    {/* Status indicator */}
                    <span className="absolute -top-1 -right-1">
                      {getStepStatusBadge(step.key)}
                    </span>
                  </div>
                  <span className="hidden md:inline">{step.label}</span>
                </button>
              ))}
            </div>
            <Progress value={(currentStep / STEPS.length) * 100} className="h-2" />
          </div>
        </div>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="flex flex-col lg:flex-row gap-6">
            {/* Input Area (2/3) */}
            <div className="flex-1 lg:w-2/3">
              <Card>
                <CardHeader>
                  <div className="flex items-center justify-between">
                    <div>
                      <CardTitle className="flex items-center gap-2">
                        {currentStepObj?.label}
                        {currentStepObj?.hasAI && (
                          <Badge variant="outline" className="text-xs bg-sky-50 text-sky-700">
                            <Sparkles className="w-3 h-3 mr-1" />
                            AI-ondersteund
                          </Badge>
                        )}
                      </CardTitle>
                      <CardDescription>
                        {currentStep === 1 && 'Bekijk en pas de projectcontext aan'}
                        {currentStep === 2 && STEP_HINTS.B?.hint}
                        {currentStep === 3 && STEP_HINTS.C?.hint}
                        {currentStep === 4 && STEP_HINTS.D?.hint}
                        {currentStep === 5 && 'Genereer uw doelenboom en beleidsdocument'}
                        {currentStep === 6 && 'Los open vraagstukken op voordat u exporteert'}
                      </CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="space-y-6">
                  {/* Step 1: Context */}
                  {currentStep === 1 && (
                    <div className="space-y-4">
                      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                        <div>
                          <Label>Titel</Label>
                          <p className="text-slate-700 font-medium mt-1">{project?.titel}</p>
                        </div>
                        <div>
                          <Label>Domein</Label>
                          <p className="text-slate-700 font-medium mt-1">{project?.domein}</p>
                        </div>
                        <div>
                          <Label>Periode</Label>
                          <p className="text-slate-700 font-medium mt-1">{project?.periode}</p>
                        </div>
                        <div>
                          <Label>Doelgroep(en)</Label>
                          <p className="text-slate-700 font-medium mt-1">{project?.doelgroepen}</p>
                        </div>
                      </div>
                      <div>
                        <Label>Probleemschets</Label>
                        <p className="text-slate-700 mt-1">{project?.probleemschets}</p>
                      </div>
                    </div>
                  )}

                  {/* Step 2: Ambitie */}
                  {currentStep === 2 && (
                    <div className="space-y-4">
                      <div>
                        <div className="flex items-center justify-between mb-2">
                          <Label htmlFor="ambitie">Ambitie (waarom)</Label>
                          <Tooltip>
                            <TooltipTrigger asChild>
                              <Button variant="ghost" size="sm" className="h-6 px-2">
                                <HelpCircle className="w-4 h-4 text-slate-400" />
                              </Button>
                            </TooltipTrigger>
                            <TooltipContent className="max-w-xs">
                              <p className="text-sm">
                                <strong>Voorbeeld:</strong> {STEP_HINTS.B?.example}
                              </p>
                            </TooltipContent>
                          </Tooltip>
                        </div>
                        <Textarea
                          id="ambitie"
                          placeholder="Beschrijf hier de ambitie van dit beleidsdomein..."
                          value={ambitie}
                          onChange={(e) => setAmbitie(e.target.value)}
                          rows={8}
                          className="resize-none"
                          data-testid="ambitie-textarea"
                        />
                        <p className="text-xs text-slate-400 mt-1">
                          {ambitie.length} tekens (minimaal 50 aanbevolen)
                        </p>
                      </div>
                    </div>
                  )}

                  {/* Step 3: Outcomes */}
                  {currentStep === 3 && (
                    <div className="space-y-6">
                      {outcomes.map((outcome, idx) => (
                        <Card key={outcome.id} className="bg-slate-50">
                          <CardContent className="p-4">
                            <div className="flex items-start justify-between gap-4">
                              <div className="flex-1">
                                <Badge variant="outline" className="mb-2">Outcome {idx + 1}</Badge>
                                <p className="font-medium text-slate-900">{outcome.statement}</p>
                                <div className="flex gap-4 mt-2 text-sm text-slate-500">
                                  <span>Doelgroep: {outcome.doelgroep}</span>
                                  <span>Termijn: {outcome.termijn}</span>
                                </div>
                              </div>
                              <Button 
                                variant="ghost" 
                                size="icon"
                                onClick={() => deleteOutcome(outcome.id)}
                                className="text-red-500 hover:text-red-700 hover:bg-red-50"
                              >
                                <Trash2 className="w-4 h-4" />
                              </Button>
                            </div>
                          </CardContent>
                        </Card>
                      ))}

                      {outcomes.length < 3 && (
                        <Card className="border-dashed">
                          <CardContent className="p-4 space-y-4">
                            <div className="flex items-center justify-between">
                              <p className="text-sm font-medium text-slate-700">Nieuwe Outcome</p>
                              <Tooltip>
                                <TooltipTrigger asChild>
                                  <Button variant="ghost" size="sm" className="h-6 px-2">
                                    <HelpCircle className="w-4 h-4 text-slate-400" />
                                  </Button>
                                </TooltipTrigger>
                                <TooltipContent className="max-w-xs">
                                  <p className="text-sm">
                                    <strong>Voorbeeld:</strong> {STEP_HINTS.C?.example}
                                  </p>
                                </TooltipContent>
                              </Tooltip>
                            </div>
                            <Textarea
                              placeholder="bijv. Voor jongeren 18-27 jaar is de gemiddelde schuld binnen 2 jaar gehalveerd"
                              value={newOutcome.statement}
                              onChange={(e) => setNewOutcome({...newOutcome, statement: e.target.value})}
                              rows={2}
                              data-testid="outcome-statement-input"
                            />
                            <div className="grid grid-cols-2 gap-4">
                              <div>
                                <Label>Doelgroep</Label>
                                <Input
                                  placeholder="bijv. Jongeren 18-27"
                                  value={newOutcome.doelgroep}
                                  onChange={(e) => setNewOutcome({...newOutcome, doelgroep: e.target.value})}
                                  data-testid="outcome-doelgroep-input"
                                />
                              </div>
                              <div>
                                <Label>Termijn</Label>
                                <Input
                                  placeholder="bijv. 2 jaar"
                                  value={newOutcome.termijn}
                                  onChange={(e) => setNewOutcome({...newOutcome, termijn: e.target.value})}
                                  data-testid="outcome-termijn-input"
                                />
                              </div>
                            </div>
                            <Button 
                              onClick={addOutcome}
                              className="bg-blue-900 hover:bg-blue-800"
                              data-testid="add-outcome-btn"
                            >
                              <Plus className="w-4 h-4 mr-2" />
                              Outcome Toevoegen
                            </Button>
                          </CardContent>
                        </Card>
                      )}
                    </div>
                  )}

                  {/* Step 4: Strategic Goals */}
                  {currentStep === 4 && (
                    <div className="space-y-6">
                      {outcomes.length === 0 ? (
                        <div className="text-center py-8 text-slate-500">
                          <AlertTriangle className="w-8 h-8 mx-auto mb-2 text-orange-500" />
                          <p>Voeg eerst outcomes toe in stap 3</p>
                        </div>
                      ) : (
                        outcomes.map((outcome) => (
                          <Card key={outcome.id}>
                            <CardHeader className="pb-3">
                              <CardTitle className="text-base">{outcome.statement}</CardTitle>
                              <CardDescription>
                                Voeg strategische doelen toe (max. 7)
                              </CardDescription>
                            </CardHeader>
                            <CardContent className="space-y-3">
                              {(strategicGoals[outcome.id] || []).map((goal, idx) => (
                                <div 
                                  key={goal.id}
                                  className="flex items-center justify-between p-3 bg-slate-50 rounded-lg"
                                >
                                  <div className="flex items-center gap-3">
                                    <Badge variant="outline">{idx + 1}</Badge>
                                    <span className="text-sm">{goal.statement}</span>
                                  </div>
                                  <Button 
                                    variant="ghost" 
                                    size="icon"
                                    onClick={() => deleteStrategicGoal(goal.id, outcome.id)}
                                    className="h-8 w-8 text-red-500 hover:text-red-700"
                                  >
                                    <Trash2 className="w-4 h-4" />
                                  </Button>
                                </div>
                              ))}

                              {(strategicGoals[outcome.id]?.length || 0) < 7 && (
                                <div className="flex gap-2">
                                  <Input
                                    placeholder="Nieuw strategisch doel..."
                                    value={newGoal[outcome.id] || ''}
                                    onChange={(e) => setNewGoal({...newGoal, [outcome.id]: e.target.value})}
                                    onKeyPress={(e) => e.key === 'Enter' && addStrategicGoal(outcome.id)}
                                    data-testid={`strategic-goal-input-${outcome.id}`}
                                  />
                                  <Button 
                                    onClick={() => addStrategicGoal(outcome.id)}
                                    className="bg-blue-900 hover:bg-blue-800"
                                    data-testid={`add-goal-btn-${outcome.id}`}
                                  >
                                    <Plus className="w-4 h-4" />
                                  </Button>
                                </div>
                              )}
                            </CardContent>
                          </Card>
                        ))
                      )}
                    </div>
                  )}

                  {/* Step 5: Generate */}
                  {currentStep === 5 && (
                    <div className="space-y-6">
                      <div className="text-center py-6">
                        <TreeDeciduous className="w-16 h-16 text-blue-900 mx-auto mb-4" />
                        <h3 className="text-xl font-semibold text-slate-900 mb-2">
                          Klaar om te genereren
                        </h3>
                        <p className="text-slate-600 max-w-md mx-auto">
                          Genereer uw doelenboom, beleidsmatige samenvatting en onduidelijkhedenlijst.
                        </p>
                      </div>

                      {exportReadiness && !exportReadiness.can_export && (
                        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
                          <div className="flex items-center gap-2 text-red-700 mb-2">
                            <XCircle className="w-5 h-5" />
                            <span className="font-semibold">Export geblokkeerd</span>
                          </div>
                          <ul className="text-sm text-red-600 space-y-1">
                            {exportReadiness.warnings.map((w, i) => (
                              <li key={i}>• {w}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      <div className="flex justify-center gap-4">
                        <Button
                          variant="outline"
                          onClick={checkExportReadiness}
                          data-testid="check-readiness-btn"
                        >
                          <ShieldCheck className="w-4 h-4 mr-2" />
                          Check Gereedheid
                        </Button>
                        <Button
                          onClick={generateDocument}
                          disabled={generating}
                          className="bg-blue-900 hover:bg-blue-800"
                          size="lg"
                          data-testid="generate-btn"
                        >
                          {generating ? (
                            <>
                              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                              Genereren...
                            </>
                          ) : (
                            <>
                              <Sparkles className="w-4 h-4 mr-2" />
                              Document Genereren
                            </>
                          )}
                        </Button>
                      </div>

                      {generatedDoc && (
                        <div className="space-y-6 mt-8">
                          <Separator />
                          
                          <Card>
                            <CardHeader>
                              <CardTitle className="text-lg">Samenvatting</CardTitle>
                            </CardHeader>
                            <CardContent>
                              <p className="text-slate-700 whitespace-pre-wrap">
                                {typeof generatedDoc.executive_summary === 'string' 
                                  ? generatedDoc.executive_summary 
                                  : JSON.stringify(generatedDoc.executive_summary, null, 2)}
                              </p>
                            </CardContent>
                          </Card>

                          <Card>
                            <CardHeader>
                              <CardTitle className="text-lg">Doelenboom</CardTitle>
                            </CardHeader>
                            <CardContent>
                              <pre className="text-sm bg-slate-50 p-4 rounded-lg overflow-auto max-h-64">
                                {JSON.stringify(generatedDoc.goal_tree, null, 2)}
                              </pre>
                            </CardContent>
                          </Card>

                          <div className="flex justify-center gap-4">
                            <Button onClick={exportJson} data-testid="final-export-json-btn">
                              <FileJson className="w-4 h-4 mr-2" />
                              Export JSON
                            </Button>
                            <Button onClick={exportPdf} className="bg-blue-900 hover:bg-blue-800" data-testid="final-export-pdf-btn">
                              <Download className="w-4 h-4 mr-2" />
                              Export PDF
                            </Button>
                          </div>
                        </div>
                      )}
                    </div>
                  )}

                  {/* Step 6: Open Points */}
                  {currentStep === 6 && (
                    <div className="space-y-6">
                      {openPoints.length === 0 ? (
                        <div className="text-center py-8 text-slate-500">
                          <CheckCircle2 className="w-12 h-12 mx-auto mb-2 text-emerald-500" />
                          <p className="text-lg font-medium">Geen open punten</p>
                          <p className="text-sm">Alle vraagstukken zijn opgelost.</p>
                        </div>
                      ) : (
                        openPoints.map((point) => (
                          <Card key={point.id} className={cn(
                            point.status === 'open' ? 'border-orange-200 bg-orange-50/50' : 'border-emerald-200 bg-emerald-50/50'
                          )}>
                            <CardContent className="p-4">
                              <div className="flex items-start justify-between gap-4">
                                <div className="flex-1">
                                  <div className="flex items-center gap-2 mb-2">
                                    <Badge variant="outline" className={cn(
                                      point.severity === 'HIGH' && 'bg-red-100 text-red-700 border-red-200',
                                      point.severity === 'MEDIUM' && 'bg-orange-100 text-orange-700 border-orange-200',
                                      point.severity === 'LOW' && 'bg-blue-100 text-blue-700 border-blue-200'
                                    )}>
                                      {point.severity}
                                    </Badge>
                                    <Badge variant="outline">{point.step_key}</Badge>
                                    <Badge variant="outline" className={cn(
                                      point.status === 'open' && 'bg-orange-100 text-orange-700',
                                      point.status === 'resolved' && 'bg-emerald-100 text-emerald-700',
                                      point.status === 'accepted' && 'bg-blue-100 text-blue-700'
                                    )}>
                                      {point.status}
                                    </Badge>
                                  </div>
                                  <p className="font-medium text-slate-900">{point.title}</p>
                                  <p className="text-sm text-slate-600 mt-1">{point.question}</p>
                                  
                                  {point.status === 'open' && (
                                    <div className="mt-4 space-y-3">
                                      <Textarea
                                        placeholder={point.severity === 'HIGH' 
                                          ? "Verplicht: geef een motivatie waarom u dit punt accepteert..." 
                                          : "Optioneel: geef een toelichting..."
                                        }
                                        id={`resolution-${point.id}`}
                                        rows={2}
                                      />
                                      <div className="flex gap-2">
                                        <Button
                                          size="sm"
                                          onClick={() => {
                                            const textarea = document.getElementById(`resolution-${point.id}`);
                                            updateOpenPoint(point.id, 'resolved', textarea?.value);
                                          }}
                                          className="bg-emerald-600 hover:bg-emerald-700"
                                        >
                                          <Check className="w-4 h-4 mr-1" />
                                          Oplossen
                                        </Button>
                                        <Button
                                          size="sm"
                                          variant="outline"
                                          onClick={() => {
                                            const textarea = document.getElementById(`resolution-${point.id}`);
                                            updateOpenPoint(point.id, 'accepted', textarea?.value);
                                          }}
                                        >
                                          Bewust open laten
                                        </Button>
                                      </div>
                                    </div>
                                  )}
                                  
                                  {point.resolution_text && (
                                    <div className="mt-3 p-2 bg-white rounded border">
                                      <p className="text-xs text-slate-500">Besluit:</p>
                                      <p className="text-sm text-slate-700">{point.resolution_text}</p>
                                    </div>
                                  )}
                                </div>
                              </div>
                            </CardContent>
                          </Card>
                        ))
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Navigation buttons */}
              <div className="flex items-center justify-between mt-6">
                <Button
                  variant="outline"
                  onClick={() => updateStep(currentStep - 1)}
                  disabled={currentStep === 1}
                  data-testid="prev-step-btn"
                >
                  <ArrowLeft className="w-4 h-4 mr-2" />
                  Terug
                </Button>

                <Button
                  variant="ghost"
                  onClick={() => toast.success('Concept opgeslagen')}
                  data-testid="save-draft-btn"
                >
                  <Save className="w-4 h-4 mr-2" />
                  Opslaan als concept
                </Button>

                <Button
                  onClick={handleNext}
                  disabled={currentStep === STEPS.length}
                  className="bg-blue-900 hover:bg-blue-800"
                  data-testid="next-step-btn"
                >
                  Volgende
                  <ArrowRight className="w-4 h-4 ml-2" />
                </Button>
              </div>
            </div>

            {/* AI Panel (1/3) - only show for AI-supported steps */}
            {currentStepObj?.hasAI && (
              <div className="lg:w-1/3">
                <Card className="sticky top-32">
                  <CardHeader className="pb-3">
                    <CardTitle className="flex items-center gap-2 text-lg">
                      <Sparkles className="w-5 h-5 text-blue-900" />
                      AI Feedback Panel
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {/* AI Action Buttons */}
                    <div className="flex gap-2 mb-4">
                      <Button 
                        variant="outline"
                        size="sm"
                        onClick={getAICoach}
                        disabled={aiLoading}
                        className="flex-1"
                        data-testid="ai-coach-btn"
                      >
                        <Wand2 className="w-4 h-4 mr-1" />
                        Coach
                      </Button>
                      <Button 
                        variant="outline"
                        size="sm"
                        onClick={getAIValidation}
                        disabled={aiLoading}
                        className="flex-1"
                        data-testid="ai-validate-btn"
                      >
                        <ShieldCheck className="w-4 h-4 mr-1" />
                        Valideer
                      </Button>
                    </div>

                    {/* Tabs for Coach/Validation */}
                    <Tabs value={activeAITab} onValueChange={setActiveAITab}>
                      <TabsList className="w-full">
                        <TabsTrigger value="coach" className="flex-1">Coach</TabsTrigger>
                        <TabsTrigger value="validation" className="flex-1">Validatie</TabsTrigger>
                      </TabsList>

                      <TabsContent value="coach" className="mt-4">
                        <ScrollArea className="h-[350px] pr-4">
                          {aiLoading && activeAITab === 'coach' ? (
                            <div className="space-y-3">
                              <Skeleton className="h-4 w-full" />
                              <Skeleton className="h-4 w-3/4" />
                              <Skeleton className="h-4 w-5/6" />
                            </div>
                          ) : coachFeedback ? (
                            <div className="space-y-4">
                              {/* Summary */}
                              <div className="ai-panel">
                                <p className="text-sm font-medium text-slate-700 mb-2">Samenvatting:</p>
                                <p className="text-sm text-slate-600">{coachFeedback.summary}</p>
                              </div>

                              {/* Feedback bullets */}
                              {coachFeedback.feedback?.length > 0 && (
                                <div>
                                  <p className="text-sm font-medium text-slate-700 mb-2">Feedback:</p>
                                  <ul className="space-y-2">
                                    {coachFeedback.feedback.map((item, idx) => (
                                      <li key={idx} className="flex items-start gap-2 text-sm text-slate-600">
                                        <span className="text-blue-900">•</span>
                                        {item}
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}

                              {/* Rewrite suggestions */}
                              {coachFeedback.rewrite_suggestions?.length > 0 && (
                                <div>
                                  <p className="text-sm font-medium text-slate-700 mb-2">Herformuleringen:</p>
                                  {coachFeedback.rewrite_suggestions.map((sug, idx) => (
                                    <div key={idx} className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg mb-2">
                                      <p className="text-sm text-slate-700 mb-2">{sug.suggested_text}</p>
                                      <Button 
                                        size="sm" 
                                        variant="outline"
                                        onClick={() => applyRewrite(sug)}
                                        className="h-7 text-xs"
                                      >
                                        <Wand2 className="w-3 h-3 mr-1" />
                                        Toepassen
                                      </Button>
                                    </div>
                                  ))}
                                </div>
                              )}

                              <Button 
                                variant="ghost" 
                                size="sm" 
                                onClick={() => setCoachFeedback(null)}
                                className="w-full"
                              >
                                <RefreshCw className="w-4 h-4 mr-2" />
                                Wissen
                              </Button>
                            </div>
                          ) : (
                            <div className="text-center text-slate-500 py-8">
                              <Wand2 className="w-8 h-8 mx-auto mb-3 text-slate-300" />
                              <p className="text-sm">
                                Klik op "Coach" voor begeleiding en suggesties
                              </p>
                            </div>
                          )}
                        </ScrollArea>
                      </TabsContent>

                      <TabsContent value="validation" className="mt-4">
                        <ScrollArea className="h-[350px] pr-4">
                          {aiLoading && activeAITab === 'validation' ? (
                            <div className="space-y-3">
                              <Skeleton className="h-4 w-full" />
                              <Skeleton className="h-4 w-3/4" />
                              <Skeleton className="h-4 w-5/6" />
                            </div>
                          ) : validation ? (
                            <div className="space-y-4">
                              {/* Validation result */}
                              <div className={cn(
                                "p-3 rounded-lg border",
                                getValidationLabelColor(validation.label)
                              )}>
                                <div className="flex items-center gap-2 mb-2">
                                  {validation.label === 'OK' && <Check className="w-5 h-5" />}
                                  {validation.label === 'WAARSCHUWING' && <AlertTriangle className="w-5 h-5" />}
                                  {validation.label === 'BLOKKADE' && <XCircle className="w-5 h-5" />}
                                  <span className="font-semibold">{validation.label}</span>
                                  <Badge variant="outline" className="ml-auto">
                                    Score: {validation.score}
                                  </Badge>
                                </div>
                              </div>

                              {/* Issues */}
                              {validation.issues?.length > 0 && (
                                <div className="space-y-2">
                                  <p className="text-sm font-medium text-slate-700">Aandachtspunten:</p>
                                  {validation.issues.map((issue, idx) => (
                                    <div 
                                      key={idx}
                                      className="p-3 bg-slate-50 rounded-lg text-sm"
                                    >
                                      <div className="flex items-center gap-2 mb-1">
                                        <Badge variant="outline" className="text-xs">
                                          {issue.type}
                                        </Badge>
                                        <Badge 
                                          variant="outline" 
                                          className={cn(
                                            "text-xs",
                                            issue.severity === 'HIGH' && 'bg-red-50 text-red-700',
                                            issue.severity === 'MEDIUM' && 'bg-orange-50 text-orange-700',
                                            issue.severity === 'LOW' && 'bg-yellow-50 text-yellow-700'
                                          )}
                                        >
                                          {issue.severity}
                                        </Badge>
                                        <Tooltip>
                                          <TooltipTrigger asChild>
                                            <Button variant="ghost" size="sm" className="h-5 w-5 p-0 ml-auto">
                                              <HelpCircle className="w-3 h-3 text-slate-400" />
                                            </Button>
                                          </TooltipTrigger>
                                          <TooltipContent>
                                            <p className="text-xs">{issue.fix_suggestion}</p>
                                          </TooltipContent>
                                        </Tooltip>
                                      </div>
                                      <p className="text-slate-700">{issue.message}</p>
                                    </div>
                                  ))}
                                </div>
                              )}

                              {/* Open points */}
                              {validation.open_points?.length > 0 && (
                                <div className="p-3 bg-orange-50 border border-orange-200 rounded-lg">
                                  <p className="text-sm font-medium text-orange-700 mb-2">
                                    <AlertCircle className="w-4 h-4 inline mr-1" />
                                    Nieuw: {validation.open_points.length} open punt(en)
                                  </p>
                                  <ul className="text-sm text-slate-700 space-y-1">
                                    {validation.open_points.map((point) => (
                                      <li key={point.id}>• {point.title}</li>
                                    ))}
                                  </ul>
                                </div>
                              )}

                              {/* Rewritten candidate */}
                              {validation.rewritten_candidate && (
                                <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg">
                                  <p className="text-sm font-medium text-emerald-700 mb-1">
                                    Suggestie:
                                  </p>
                                  <p className="text-sm text-slate-700">
                                    {validation.rewritten_candidate}
                                  </p>
                                </div>
                              )}

                              <Button 
                                variant="ghost" 
                                size="sm" 
                                onClick={() => setValidation(null)}
                                className="w-full"
                              >
                                <RefreshCw className="w-4 h-4 mr-2" />
                                Wissen
                              </Button>
                            </div>
                          ) : (
                            <div className="text-center text-slate-500 py-8">
                              <ShieldCheck className="w-8 h-8 mx-auto mb-3 text-slate-300" />
                              <p className="text-sm">
                                Klik op "Valideer" voor kwaliteitscheck
                              </p>
                            </div>
                          )}
                        </ScrollArea>
                      </TabsContent>
                    </Tabs>
                  </CardContent>
                </Card>
              </div>
            )}
          </div>
        </main>
      </div>
    </TooltipProvider>
  );
}
