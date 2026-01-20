import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { projectsAPI, wizardAPI, outcomesAPI, strategicGoalsAPI, aiAPI, exportAPI } from '../lib/api';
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
  RefreshCw
} from 'lucide-react';
import { toast } from 'sonner';

const STEPS = [
  { key: 'context', label: 'Context', number: 1 },
  { key: 'ambitie', label: 'Ambitie', number: 2 },
  { key: 'outcomes', label: 'Outcomes', number: 3 },
  { key: 'strategic_goals', label: 'Strategische Doelen', number: 4 },
  { key: 'generate', label: 'Genereren', number: 5 }
];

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
  
  // AI state
  const [aiLoading, setAiLoading] = useState(false);
  const [aiFeedback, setAiFeedback] = useState(null);
  const [validation, setValidation] = useState(null);
  
  // Generated document
  const [generatedDoc, setGeneratedDoc] = useState(null);
  const [generating, setGenerating] = useState(false);

  // Load project data
  useEffect(() => {
    loadProjectData();
  }, [projectId]);

  const loadProjectData = async () => {
    try {
      const [projectRes, wizardRes, outcomesRes] = await Promise.all([
        projectsAPI.getOne(projectId),
        wizardAPI.getData(projectId),
        outcomesAPI.getByProject(projectId)
      ]);
      
      setProject(projectRes.data);
      setCurrentStep(projectRes.data.current_step || 1);
      
      // Load wizard step data
      if (wizardRes.data.steps?.ambitie) {
        setAmbitie(wizardRes.data.steps.ambitie.tekst || '');
      }
      
      // Load outcomes and their strategic goals
      const loadedOutcomes = outcomesRes.data;
      setOutcomes(loadedOutcomes);
      
      // Load strategic goals for each outcome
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
    try {
      await wizardAPI.updateStep(projectId, step);
    } catch (error) {
      console.error('Failed to update step:', error);
    }
  };

  // AI Coach
  const getAIFeedback = async (stepKey, content) => {
    if (!content) {
      toast.error('Vul eerst tekst in voor feedback');
      return;
    }
    setAiLoading(true);
    setAiFeedback(null);
    try {
      const response = await aiAPI.coach({
        project_id: projectId,
        step_key: stepKey,
        content,
        context: { project_titel: project?.titel, doelgroepen: project?.doelgroepen }
      });
      setAiFeedback(response.data.feedback);
    } catch (error) {
      toast.error('AI Coach tijdelijk niet beschikbaar');
    } finally {
      setAiLoading(false);
    }
  };

  // AI Validation
  const validateContent = async (stepKey, content) => {
    if (!content) return;
    setAiLoading(true);
    setValidation(null);
    try {
      const response = await aiAPI.validate({
        project_id: projectId,
        step_key: stepKey,
        content,
        context: { project_titel: project?.titel, doelgroepen: project?.doelgroepen }
      });
      setValidation(response.data);
    } catch (error) {
      console.error('Validation failed:', error);
    } finally {
      setAiLoading(false);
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

  // Generate document
  const generateDocument = async () => {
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
      toast.success('Export gedownload');
    } catch (error) {
      toast.error('Export mislukt');
    }
  };

  // Navigation
  const canGoNext = () => {
    switch (currentStep) {
      case 1: return project?.titel;
      case 2: return ambitie.length > 50;
      case 3: return outcomes.length > 0;
      case 4: return Object.values(strategicGoals).some(g => g.length > 0);
      default: return true;
    }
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

  return (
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
                    <span>Opgeslagen</span>
                  </>
                ) : null}
              </div>
              
              <Button 
                variant="outline"
                onClick={exportJson}
                data-testid="export-json-btn"
              >
                <FileJson className="w-4 h-4 mr-2" />
                Export JSON
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Progress bar */}
      <div className="bg-white border-b border-slate-200 py-4">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between mb-3">
            {STEPS.map((step, idx) => (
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
                  "w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold border-2",
                  currentStep === step.number 
                    ? "border-blue-900 text-blue-900 bg-blue-50" 
                    : currentStep > step.number 
                      ? "border-emerald-600 bg-emerald-600 text-white"
                      : "border-slate-300 text-slate-400"
                )}>
                  {currentStep > step.number ? <Check className="w-4 h-4" /> : step.number}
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
                <CardTitle>{STEPS[currentStep - 1]?.label}</CardTitle>
                <CardDescription>
                  {currentStep === 1 && 'Bekijk en pas de projectcontext aan'}
                  {currentStep === 2 && 'Beschrijf de ambitie voor dit beleidsdomein'}
                  {currentStep === 3 && 'Definieer de gewenste outcomes (max. 3)'}
                  {currentStep === 4 && 'Voeg strategische doelen toe per outcome (max. 5-7)'}
                  {currentStep === 5 && 'Genereer uw doelenboom en beleidsdocument'}
                </CardDescription>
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
                      <Label htmlFor="ambitie">Ambitie (waarom)</Label>
                      <p className="text-sm text-slate-500 mb-2">
                        Beschrijf de ambitie die u wilt realiseren. Wat wilt u bereiken en waarom is dit belangrijk?
                      </p>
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
                    <div className="flex gap-2">
                      <Button 
                        variant="outline"
                        onClick={() => getAIFeedback('ambitie', ambitie)}
                        disabled={aiLoading || !ambitie}
                        data-testid="ai-feedback-btn"
                      >
                        <Sparkles className="w-4 h-4 mr-2" />
                        AI Feedback
                      </Button>
                      <Button 
                        variant="outline"
                        onClick={() => validateContent('ambitie', ambitie)}
                        disabled={aiLoading || !ambitie}
                        data-testid="validate-btn"
                      >
                        <Check className="w-4 h-4 mr-2" />
                        Valideren
                      </Button>
                    </div>
                  </div>
                )}

                {/* Step 3: Outcomes */}
                {currentStep === 3 && (
                  <div className="space-y-6">
                    {/* Existing outcomes */}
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

                    {/* Add new outcome */}
                    {outcomes.length < 3 && (
                      <Card className="border-dashed">
                        <CardContent className="p-4 space-y-4">
                          <p className="text-sm font-medium text-slate-700">Nieuwe Outcome</p>
                          <p className="text-xs text-slate-500">
                            Template: "Voor [doelgroep] is [situatie] binnen [termijn] [meetbaar anders]."
                          </p>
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
                            {/* Existing goals */}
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

                            {/* Add new goal */}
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
                        Genereer uw doelenboom, beleidsmatige samenvatting en onduidelijkhedenlijst op basis van de ingevoerde gegevens.
                      </p>
                    </div>

                    <div className="flex justify-center gap-4">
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

                    {/* Generated content */}
                    {generatedDoc && (
                      <div className="space-y-6 mt-8">
                        <Separator />
                        
                        {/* Executive Summary */}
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

                        {/* Goal Tree */}
                        <Card>
                          <CardHeader>
                            <CardTitle className="text-lg">Doelenboom</CardTitle>
                          </CardHeader>
                          <CardContent>
                            <pre className="text-sm bg-slate-50 p-4 rounded-lg overflow-auto">
                              {JSON.stringify(generatedDoc.goal_tree, null, 2)}
                            </pre>
                          </CardContent>
                        </Card>

                        {/* Open Points */}
                        {generatedDoc.open_points?.length > 0 && (
                          <Card>
                            <CardHeader>
                              <CardTitle className="text-lg flex items-center gap-2">
                                <AlertTriangle className="w-5 h-5 text-orange-500" />
                                Open Punten
                              </CardTitle>
                            </CardHeader>
                            <CardContent>
                              <ul className="space-y-2">
                                {generatedDoc.open_points.map((point, idx) => (
                                  <li key={idx} className="flex items-start gap-2 text-slate-700">
                                    <span className="text-orange-500">•</span>
                                    {point}
                                  </li>
                                ))}
                              </ul>
                            </CardContent>
                          </Card>
                        )}

                        <div className="flex justify-center">
                          <Button onClick={exportJson} size="lg" data-testid="final-export-btn">
                            <Download className="w-4 h-4 mr-2" />
                            Volledige Export Downloaden
                          </Button>
                        </div>
                      </div>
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
                onClick={() => {
                  toast.success('Concept opgeslagen');
                }}
                data-testid="save-draft-btn"
              >
                <Save className="w-4 h-4 mr-2" />
                Opslaan als concept
              </Button>

              <Button
                onClick={() => updateStep(currentStep + 1)}
                disabled={currentStep === STEPS.length || !canGoNext()}
                className="bg-blue-900 hover:bg-blue-800"
                data-testid="next-step-btn"
              >
                Volgende
                <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
            </div>
          </div>

          {/* AI Panel (1/3) */}
          <div className="lg:w-1/3">
            <Card className="sticky top-32">
              <CardHeader className="pb-3">
                <CardTitle className="flex items-center gap-2 text-lg">
                  <Sparkles className="w-5 h-5 text-blue-900" />
                  AI Coach
                </CardTitle>
                <CardDescription>
                  Feedback en validatie
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ScrollArea className="h-[400px] pr-4">
                  {aiLoading ? (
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
                              </div>
                              <p className="text-slate-700">{issue.message}</p>
                              {issue.fix_suggestion && (
                                <p className="text-slate-500 mt-1 text-xs">
                                  💡 {issue.fix_suggestion}
                                </p>
                              )}
                            </div>
                          ))}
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

                      {/* Open points */}
                      {validation.open_points?.length > 0 && (
                        <div className="p-3 bg-orange-50 border border-orange-200 rounded-lg">
                          <p className="text-sm font-medium text-orange-700 mb-1">
                            Open punten:
                          </p>
                          <ul className="text-sm text-slate-700 space-y-1">
                            {validation.open_points.map((point, idx) => (
                              <li key={idx}>• {point}</li>
                            ))}
                          </ul>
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
                  ) : aiFeedback ? (
                    <div className="space-y-4">
                      <div className="ai-panel">
                        <p className="text-sm text-slate-700 whitespace-pre-wrap">
                          {aiFeedback}
                        </p>
                      </div>
                      <Button 
                        variant="ghost" 
                        size="sm" 
                        onClick={() => setAiFeedback(null)}
                        className="w-full"
                      >
                        <RefreshCw className="w-4 h-4 mr-2" />
                        Wissen
                      </Button>
                    </div>
                  ) : (
                    <div className="text-center text-slate-500 py-8">
                      <Sparkles className="w-8 h-8 mx-auto mb-3 text-slate-300" />
                      <p className="text-sm">
                        Klik op "AI Feedback" of "Valideren" om suggesties te ontvangen
                      </p>
                    </div>
                  )}
                </ScrollArea>
              </CardContent>
            </Card>
          </div>
        </div>
      </main>
    </div>
  );
}
