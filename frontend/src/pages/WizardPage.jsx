import { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { projectsAPI, wizardAPI, outcomesAPI, strategicGoalsAPI, mechanismsAPI, yearGoalsAPI, interventionsAPI, indicatorsAPI, aiAPI, exportAPI, openPointsAPI, adminAPI, pcAPI } from '../lib/api';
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
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { 
  ArrowLeft, ArrowRight, Save, TreeDeciduous, Sparkles, Check, AlertTriangle,
  XCircle, Plus, Trash2, Download, FileJson, Home, Loader2, CheckCircle2,
  RefreshCw, HelpCircle, FileText, Wand2, ShieldCheck, AlertCircle, Target,
  Lightbulb, Calendar, Activity, BarChart3, CheckCheck, Lock, Building2, Users, Briefcase
} from 'lucide-react';
import { toast } from 'sonner';

const STEPS = [
  { key: 'A', label: 'Context', number: 1, hasAI: false, icon: FileText },
  { key: 'B', label: 'Ambitie', number: 2, hasAI: true, icon: Target },
  { key: 'C', label: 'Outcomes', number: 3, hasAI: true, icon: CheckCircle2 },
  { key: 'D', label: 'Strategische Doelen', number: 4, hasAI: true, icon: TreeDeciduous },
  { key: 'E', label: 'Mechanismen', number: 5, hasAI: true, icon: Lightbulb },
  { key: 'F', label: 'Jaardoelen', number: 6, hasAI: true, icon: Calendar },
  { key: 'G', label: 'Interventies', number: 7, hasAI: true, icon: Activity },
  { key: 'H', label: 'Indicatoren', number: 8, hasAI: true, icon: BarChart3 },
  { key: 'J', label: 'Open Punten', number: 9, hasAI: false, icon: AlertCircle },
  { key: 'I', label: 'Genereren', number: 10, hasAI: false, icon: Sparkles }
];

const STEP_HINTS = {
  B: { hint: "Beschrijf de langetermijnvisie zonder interventies te noemen.", example: "Onze ambitie is dat alle inwoners financieel zelfredzaam zijn..." },
  C: { hint: "Template: Voor [doelgroep] is [situatie] binnen [termijn] [meetbaar anders].", example: "Voor jongeren 18-27 jaar is de gemiddelde schuldenlast binnen 2 jaar gehalveerd." },
  D: { hint: "Max 5-7 doelen per outcome, hiërarchisch correct.", example: "Vroegsignalering van schulden verbeteren door samenwerking met ketenpartners." },
  E: { hint: "Verklaar waarom de strategie werkt (causaliteit). Benoem aannames en risico's.", example: "Door vroegsignalering kunnen we schulden aanpakken voordat ze problematisch worden, omdat..." },
  F: { hint: "Concrete, meetbare doelen voor 1 jaar. Haalbaar binnen het jaar.", example: "In 2025 zijn 500 jongeren bereikt met preventieve schuldhulp." },
  G: { hint: "Activiteiten gekoppeld aan jaardoelen. Wie, wat, wanneer.", example: "Training schuldenpreventie voor jongerenwerkers (Q1-Q2, afdeling Jeugd)." },
  H: { hint: "Minimaal 1 outcome-indicator per jaardoel. Definieer eenheid, bron, frequentie.", example: "Indicator: Aantal jongeren met problematische schulden | Eenheid: aantal | Bron: CBS | Frequentie: jaarlijks" }
};

export default function WizardPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  
  const [project, setProject] = useState(null);
  const [loading, setLoading] = useState(true);
  const [currentStep, setCurrentStep] = useState(1);
  const [saving, setSaving] = useState(false);
  const [lastSaved, setLastSaved] = useState(null);
  const [completedSteps, setCompletedSteps] = useState({});
  
  // P&C Reference Data
  const [domains, setDomains] = useState([]);
  const [policyFields, setPolicyFields] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [teams, setTeams] = useState([]);
  const [programs, setPrograms] = useState([]);
  const [subPrograms, setSubPrograms] = useState([]);
  const [pcStatus, setPcStatus] = useState(null);
  
  // Step data
  const [ambitie, setAmbitie] = useState('');
  const [outcomes, setOutcomes] = useState([]);
  const [strategicGoals, setStrategicGoals] = useState({});
  const [mechanisms, setMechanisms] = useState({});
  const [yearGoals, setYearGoals] = useState({});
  const [interventions, setInterventions] = useState({});
  const [indicators, setIndicators] = useState({});
  const [openPoints, setOpenPoints] = useState([]);
  
  // New item forms
  const [newOutcome, setNewOutcome] = useState({ statement: '', doelgroep: '', termijn: '' });
  const [newGoal, setNewGoal] = useState({});
  const [newMechanism, setNewMechanism] = useState({});
  const [newYearGoal, setNewYearGoal] = useState({});
  const [newIntervention, setNewIntervention] = useState({});
  const [newIndicator, setNewIndicator] = useState({});
  
  // AI state
  const [aiLoading, setAiLoading] = useState(false);
  const [coachFeedback, setCoachFeedback] = useState(null);
  const [validation, setValidation] = useState(null);
  const [activeAITab, setActiveAITab] = useState('coach');
  
  // Export state
  const [generatedDoc, setGeneratedDoc] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [exportReadiness, setExportReadiness] = useState(null);

  // Load P&C Reference Data
  const loadPCReferenceData = async () => {
    try {
      const [domainsRes, deptsRes, progsRes] = await Promise.all([
        adminAPI.getDomains(),
        adminAPI.getDepartments(),
        adminAPI.getPrograms()
      ]);
      setDomains(domainsRes.data || []);
      setDepartments(deptsRes.data || []);
      setPrograms(progsRes.data || []);
    } catch (err) {
      console.error('Failed to load P&C reference data:', err);
    }
  };

  // Load policy fields when domain changes
  const loadPolicyFields = async (domainId) => {
    if (!domainId) {
      setPolicyFields([]);
      return;
    }
    try {
      const res = await adminAPI.getPolicyFields(domainId);
      setPolicyFields(res.data || []);
    } catch (err) {
      console.error('Failed to load policy fields:', err);
    }
  };

  // Load teams when department changes
  const loadTeams = async (deptId) => {
    if (!deptId) {
      setTeams([]);
      return;
    }
    try {
      const res = await adminAPI.getTeams(deptId);
      setTeams(res.data || []);
    } catch (err) {
      console.error('Failed to load teams:', err);
    }
  };

  // Load subprograms when program changes
  const loadSubPrograms = async (progId) => {
    if (!progId) {
      setSubPrograms([]);
      return;
    }
    try {
      const res = await adminAPI.getSubPrograms(progId);
      setSubPrograms(res.data || []);
    } catch (err) {
      console.error('Failed to load subprograms:', err);
    }
  };

  // Load P&C status
  const loadPCStatus = async () => {
    try {
      const res = await pcAPI.getProjectStatus(projectId);
      setPcStatus(res.data);
    } catch (err) {
      console.error('Failed to load P&C status:', err);
    }
  };

  useEffect(() => {
    loadProjectData();
    loadPCReferenceData();
  }, [projectId]);

  const loadProjectData = async () => {
    try {
      const [projectRes, wizardRes, outcomesRes, openPointsRes] = await Promise.all([
        projectsAPI.getOne(projectId),
        wizardAPI.getData(projectId),
        outcomesAPI.getByProject(projectId),
        openPointsAPI.getByProject(projectId)
      ]);
      
      const proj = projectRes.data;
      setProject(proj);
      setCurrentStep(proj.current_step || 1);
      setOpenPoints(openPointsRes.data || []);
      setCompletedSteps(proj.completed_steps || {});
      
      // Load dependent P&C data if present
      if (proj.domain_id) {
        loadPolicyFields(proj.domain_id);
      }
      if (proj.department_id) {
        loadTeams(proj.department_id);
      }
      if (proj.program_id) {
        loadSubPrograms(proj.program_id);
      }
      
      // Load P&C status
      loadPCStatus();
      
      if (wizardRes.data.steps?.ambitie?.data) {
        setAmbitie(wizardRes.data.steps.ambitie.data.tekst || '');
      }
      
      const loadedOutcomes = outcomesRes.data;
      setOutcomes(loadedOutcomes);
      
      // Load all related data
      const goalsMap = {};
      const mechMap = {};
      const ygMap = {};
      const intMap = {};
      const indMap = {};
      
      for (const outcome of loadedOutcomes) {
        try {
          const goalsRes = await strategicGoalsAPI.getByOutcome(outcome.id);
          goalsMap[outcome.id] = goalsRes.data;
          
          for (const goal of goalsRes.data) {
            try {
              const [mechRes, ygRes] = await Promise.all([
                mechanismsAPI.getByGoal(goal.id),
                yearGoalsAPI.getByGoal(goal.id)
              ]);
              mechMap[goal.id] = mechRes.data;
              ygMap[goal.id] = ygRes.data;
              
              for (const yg of ygRes.data) {
                try {
                  const [intRes, indRes] = await Promise.all([
                    interventionsAPI.getByYearGoal(yg.id),
                    indicatorsAPI.getByYearGoal(yg.id)
                  ]);
                  intMap[yg.id] = intRes.data;
                  indMap[yg.id] = indRes.data;
                } catch (e) {
                  intMap[yg.id] = [];
                  indMap[yg.id] = [];
                }
              }
            } catch (e) {
              mechMap[goal.id] = [];
              ygMap[goal.id] = [];
            }
          }
        } catch (e) {
          goalsMap[outcome.id] = [];
        }
      }
      
      setStrategicGoals(goalsMap);
      setMechanisms(mechMap);
      setYearGoals(ygMap);
      setInterventions(intMap);
      setIndicators(indMap);
      
    } catch (error) {
      toast.error('Kon project niet laden');
      navigate('/dashboard');
    } finally {
      setLoading(false);
    }
  };

  const autosave = useCallback(async (stepKey, data) => {
    setSaving(true);
    try {
      await wizardAPI.save({ project_id: projectId, step_key: stepKey, data });
      setLastSaved(new Date());
    } catch (error) {
      console.error('Autosave failed:', error);
    } finally {
      setSaving(false);
    }
  }, [projectId]);

  useEffect(() => {
    if (!ambitie || loading) return;
    const timer = setTimeout(() => autosave('ambitie', { tekst: ambitie }), 1000);
    return () => clearTimeout(timer);
  }, [ambitie, autosave, loading]);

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

  // Update P&C field
  const updatePCField = async (field, value) => {
    try {
      const res = await projectsAPI.update(projectId, { [field]: value });
      setProject(res.data);
      
      // Load dependent data
      if (field === 'domain_id') {
        loadPolicyFields(value);
        // Clear policy field if domain changed
        if (project?.policy_field_id) {
          await projectsAPI.update(projectId, { policy_field_id: null });
        }
      } else if (field === 'department_id') {
        loadTeams(value);
        // Clear team if department changed
        if (project?.team_id) {
          await projectsAPI.update(projectId, { team_id: null });
        }
      } else if (field === 'program_id') {
        loadSubPrograms(value);
        // Clear subprogram if program changed
        if (project?.subprogram_id) {
          await projectsAPI.update(projectId, { subprogram_id: null });
        }
      }
      
      // Reload P&C status
      loadPCStatus();
      toast.success('P&C metadata bijgewerkt');
    } catch (error) {
      console.error('Failed to update P&C field:', error);
      toast.error('Kon P&C veld niet bijwerken');
    }
  };

  // Mark step as completed/ready
  const markStepCompleted = async (stepKey) => {
    const newCompleted = { ...completedSteps, [stepKey]: true };
    setCompletedSteps(newCompleted);
    
    try {
      await projectsAPI.update(projectId, { completed_steps: newCompleted });
      toast.success(`Stap ${stepKey} is gereedgemeld`);
      
      // Auto advance to next step
      if (currentStep < STEPS.length) {
        updateStep(currentStep + 1);
      }
    } catch (error) {
      console.error('Failed to mark step completed:', error);
      toast.error('Kon stap niet gereedmelden');
    }
  };

  // Reopen a completed step
  const reopenStep = async (stepKey) => {
    const newCompleted = { ...completedSteps };
    delete newCompleted[stepKey];
    setCompletedSteps(newCompleted);
    
    try {
      await projectsAPI.update(projectId, { completed_steps: newCompleted });
      toast.info(`Stap ${stepKey} is heropend`);
    } catch (error) {
      console.error('Failed to reopen step:', error);
    }
  };

  const getCurrentStepKey = () => STEPS[currentStep - 1]?.key || 'A';

  // AI functions
  const getAIContent = () => {
    const stepKey = getCurrentStepKey();
    switch (stepKey) {
      case 'B': return ambitie;
      case 'C': return JSON.stringify(outcomes);
      case 'D': return JSON.stringify({ outcomes, strategicGoals });
      case 'E': return JSON.stringify({ strategicGoals, mechanisms });
      case 'F': return JSON.stringify({ strategicGoals, yearGoals });
      case 'G': return JSON.stringify({ yearGoals, interventions });
      case 'H': return JSON.stringify({ yearGoals, indicators });
      default: return '';
    }
  };

  const getAICoach = async () => {
    const content = getAIContent();
    if (!content || content === '[]' || content === '{}') {
      toast.error('Vul eerst content in voor coaching');
      return;
    }
    setAiLoading(true);
    setActiveAITab('coach');
    try {
      const response = await aiAPI.coach({
        project_id: projectId,
        step_key: getCurrentStepKey(),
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

  const getAIValidation = async () => {
    const content = getAIContent();
    if (!content || content === '[]' || content === '{}') {
      toast.error('Vul eerst content in voor validatie');
      return;
    }
    setAiLoading(true);
    setActiveAITab('validation');
    try {
      const response = await aiAPI.validate({
        project_id: projectId,
        step_key: getCurrentStepKey(),
        content,
        context: { project_titel: project?.titel, doelgroepen: project?.doelgroepen }
      });
      setValidation(response.data);
      const projectRes = await projectsAPI.getOne(projectId);
      setProject(projectRes.data);
      const opRes = await openPointsAPI.getByProject(projectId);
      setOpenPoints(opRes.data || []);
    } catch (error) {
      toast.error('AI Validator tijdelijk niet beschikbaar');
    } finally {
      setAiLoading(false);
    }
  };

  const applyRewrite = (suggestion) => {
    if (getCurrentStepKey() === 'B') {
      setAmbitie(suggestion.suggested_text);
      toast.success('Herformulering toegepast');
    }
  };

  // CRUD functions for outcomes
  const addOutcome = async () => {
    if (!newOutcome.statement || !newOutcome.doelgroep || !newOutcome.termijn) {
      toast.error('Vul alle velden in');
      return;
    }
    try {
      const response = await outcomesAPI.create({ project_id: projectId, ...newOutcome });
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

  // Strategic goals
  const addStrategicGoal = async (outcomeId) => {
    const statement = newGoal[outcomeId];
    if (!statement) { toast.error('Vul een doel in'); return; }
    try {
      const response = await strategicGoalsAPI.create({ outcome_id: outcomeId, statement });
      setStrategicGoals({ ...strategicGoals, [outcomeId]: [...(strategicGoals[outcomeId] || []), response.data] });
      setMechanisms({ ...mechanisms, [response.data.id]: [] });
      setYearGoals({ ...yearGoals, [response.data.id]: [] });
      setNewGoal({ ...newGoal, [outcomeId]: '' });
      toast.success('Strategisch doel toegevoegd');
    } catch (error) {
      toast.error('Kon doel niet toevoegen');
    }
  };

  const deleteStrategicGoal = async (goalId, outcomeId) => {
    try {
      await strategicGoalsAPI.delete(goalId);
      setStrategicGoals({ ...strategicGoals, [outcomeId]: strategicGoals[outcomeId].filter(g => g.id !== goalId) });
      toast.success('Strategisch doel verwijderd');
    } catch (error) {
      toast.error('Kon doel niet verwijderen');
    }
  };

  // Mechanisms (Step E)
  const addMechanism = async (goalId) => {
    const data = newMechanism[goalId];
    if (!data?.statement) { toast.error('Vul een mechanisme in'); return; }
    try {
      const response = await mechanismsAPI.create({ strategic_goal_id: goalId, ...data });
      setMechanisms({ ...mechanisms, [goalId]: [...(mechanisms[goalId] || []), response.data] });
      setNewMechanism({ ...newMechanism, [goalId]: { statement: '', assumptions: '', risks: '' } });
      toast.success('Mechanisme toegevoegd');
    } catch (error) {
      toast.error('Kon mechanisme niet toevoegen');
    }
  };

  const deleteMechanism = async (mechId, goalId) => {
    try {
      await mechanismsAPI.delete(mechId);
      setMechanisms({ ...mechanisms, [goalId]: mechanisms[goalId].filter(m => m.id !== mechId) });
      toast.success('Mechanisme verwijderd');
    } catch (error) {
      toast.error('Kon mechanisme niet verwijderen');
    }
  };

  // Year Goals (Step F)
  const addYearGoal = async (goalId) => {
    const data = newYearGoal[goalId];
    if (!data?.statement || !data?.year) { toast.error('Vul statement en jaar in'); return; }
    try {
      const response = await yearGoalsAPI.create({ strategic_goal_id: goalId, statement: data.statement, year: parseInt(data.year) });
      setYearGoals({ ...yearGoals, [goalId]: [...(yearGoals[goalId] || []), response.data] });
      setInterventions({ ...interventions, [response.data.id]: [] });
      setIndicators({ ...indicators, [response.data.id]: [] });
      setNewYearGoal({ ...newYearGoal, [goalId]: { statement: '', year: new Date().getFullYear() } });
      toast.success('Jaardoel toegevoegd');
    } catch (error) {
      toast.error('Kon jaardoel niet toevoegen');
    }
  };

  const deleteYearGoal = async (ygId, goalId) => {
    try {
      await yearGoalsAPI.delete(ygId);
      setYearGoals({ ...yearGoals, [goalId]: yearGoals[goalId].filter(y => y.id !== ygId) });
      toast.success('Jaardoel verwijderd');
    } catch (error) {
      toast.error('Kon jaardoel niet verwijderen');
    }
  };

  // Interventions (Step G)
  const addIntervention = async (ygId) => {
    const data = newIntervention[ygId];
    if (!data?.statement) { toast.error('Vul een interventie in'); return; }
    try {
      const response = await interventionsAPI.create({ year_goal_id: ygId, ...data });
      setInterventions({ ...interventions, [ygId]: [...(interventions[ygId] || []), response.data] });
      setNewIntervention({ ...newIntervention, [ygId]: { statement: '', owner: '', timeline: '', budget_tag: '' } });
      toast.success('Interventie toegevoegd');
    } catch (error) {
      toast.error('Kon interventie niet toevoegen');
    }
  };

  const deleteIntervention = async (intId, ygId) => {
    try {
      await interventionsAPI.delete(intId);
      setInterventions({ ...interventions, [ygId]: interventions[ygId].filter(i => i.id !== intId) });
      toast.success('Interventie verwijderd');
    } catch (error) {
      toast.error('Kon interventie niet verwijderen');
    }
  };

  // Indicators (Step H)
  const addIndicator = async (ygId) => {
    const data = newIndicator[ygId];
    if (!data?.definition || !data?.indicator_type) { toast.error('Vul definitie en type in'); return; }
    try {
      const response = await indicatorsAPI.create({ year_goal_id: ygId, ...data });
      setIndicators({ ...indicators, [ygId]: [...(indicators[ygId] || []), response.data] });
      setNewIndicator({ ...newIndicator, [ygId]: { indicator_type: '', definition: '', unit: '', source: '', frequency: '', owner: '' } });
      toast.success('Indicator toegevoegd');
    } catch (error) {
      toast.error('Kon indicator niet toevoegen');
    }
  };

  const deleteIndicator = async (indId, ygId) => {
    try {
      await indicatorsAPI.delete(indId);
      setIndicators({ ...indicators, [ygId]: indicators[ygId].filter(i => i.id !== indId) });
      toast.success('Indicator verwijderd');
    } catch (error) {
      toast.error('Kon indicator niet verwijderen');
    }
  };

  // Open Points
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

  // Export functions
  const checkExportReadiness = async () => {
    try {
      const response = await exportAPI.checkReadiness(projectId);
      setExportReadiness(response.data);
      return response.data;
    } catch (error) {
      return null;
    }
  };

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

  const exportPdf = async () => {
    const readiness = await checkExportReadiness();
    if (readiness && !readiness.can_export) {
      toast.error('Export geblokkeerd');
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

  const handleNext = async () => {
    const currentStepObj = STEPS[currentStep - 1];
    if (currentStepObj?.hasAI) {
      await getAIValidation();
    }
    if (currentStep < STEPS.length) {
      updateStep(currentStep + 1);
    }
  };

  const getStepStatusBadge = (stepKey) => {
    const status = project?.step_statuses?.[stepKey];
    if (!status) return null;
    if (status === 'OK') return <CheckCircle2 className="w-3 h-3 text-emerald-600" />;
    if (status === 'WAARSCHUWING') return <AlertTriangle className="w-3 h-3 text-orange-500" />;
    if (status === 'BLOKKADE') return <XCircle className="w-3 h-3 text-red-500" />;
    return null;
  };

  // Get all strategic goals flattened
  const getAllStrategicGoals = () => {
    return Object.entries(strategicGoals).flatMap(([outcomeId, goals]) => 
      goals.map(g => ({ ...g, outcomeId }))
    );
  };

  // Get all year goals flattened
  const getAllYearGoals = () => {
    return Object.entries(yearGoals).flatMap(([goalId, ygs]) =>
      ygs.map(yg => ({ ...yg, strategicGoalId: goalId }))
    );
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
  const StepIcon = currentStepObj?.icon || FileText;

  return (
    <TooltipProvider>
      <div className="min-h-screen bg-sky-50">
        {/* Header */}
        <header className="bg-white border-b border-slate-200 sticky top-0 z-50">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center justify-between h-16">
              <div className="flex items-center gap-4">
                <Button variant="ghost" size="icon" onClick={() => navigate('/dashboard')} data-testid="back-to-dashboard">
                  <Home className="w-5 h-5" />
                </Button>
                <div>
                  <h1 className="font-semibold text-slate-900 truncate max-w-xs">{project?.titel}</h1>
                  <div className="flex items-center gap-2 text-xs text-slate-500">
                    <Badge variant="outline" className="text-xs">{project?.domein}</Badge>
                    <span>{project?.periode}</span>
                  </div>
                </div>
              </div>
              
              <div className="flex items-center gap-3">
                <div className="hidden sm:flex items-center gap-2 text-sm text-slate-500">
                  {saving ? (
                    <><Loader2 className="w-4 h-4 animate-spin" /><span>Opslaan...</span></>
                  ) : lastSaved ? (
                    <><CheckCircle2 className="w-4 h-4 text-emerald-500" /><span className="text-xs">Laatst opgeslagen: {lastSaved.toLocaleTimeString('nl-NL', { hour: '2-digit', minute: '2-digit' })}</span></>
                  ) : null}
                </div>
                <Button variant="outline" size="sm" onClick={exportJson} data-testid="export-json-btn">
                  <FileJson className="w-4 h-4 mr-1" />JSON
                </Button>
                <Button variant="outline" size="sm" onClick={exportPdf} data-testid="export-pdf-btn">
                  <FileText className="w-4 h-4 mr-1" />PDF
                </Button>
              </div>
            </div>
          </div>
        </header>

        {/* Step Navigation */}
        <div className="bg-white border-b border-slate-200 py-3">
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <div className="flex items-center gap-1 overflow-x-auto pb-2">
              {STEPS.map((step) => {
                const Icon = step.icon;
                return (
                  <button
                    key={step.key}
                    onClick={() => updateStep(step.number)}
                    className={cn(
                      "flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-all whitespace-nowrap",
                      currentStep === step.number 
                        ? "bg-blue-900 text-white" 
                        : currentStep > step.number 
                          ? "bg-emerald-50 text-emerald-700 hover:bg-emerald-100"
                          : "bg-slate-100 text-slate-500 hover:bg-slate-200"
                    )}
                    data-testid={`step-${step.number}-btn`}
                  >
                    <Icon className="w-4 h-4" />
                    <span className="hidden md:inline">{step.label}</span>
                    <span className="md:hidden">{step.key}</span>
                    {getStepStatusBadge(step.key)}
                  </button>
                );
              })}
            </div>
            <Progress value={(currentStep / STEPS.length) * 100} className="h-1.5 mt-2" />
          </div>
        </div>

        {/* Main Content */}
        <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex flex-col lg:flex-row gap-6">
            {/* Input Area */}
            <div className="flex-1 lg:w-2/3">
              <Card>
                <CardHeader className="pb-4">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-blue-100 flex items-center justify-center">
                      <StepIcon className="w-5 h-5 text-blue-900" />
                    </div>
                    <div>
                      <CardTitle className="flex items-center gap-2">
                        {currentStepObj?.label}
                        {currentStepObj?.hasAI && (
                          <Badge variant="outline" className="text-xs bg-sky-50 text-sky-700">
                            <Sparkles className="w-3 h-3 mr-1" />AI
                          </Badge>
                        )}
                      </CardTitle>
                      <CardDescription>{STEP_HINTS[currentStepObj?.key]?.hint || ''}</CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="space-y-6">
                  
                  {/* Step A: Context */}
                  {currentStep === 1 && (
                    <div className="space-y-6">
                      {/* P&C Alignment Banner */}
                      {pcStatus && !pcStatus.is_complete && (
                        <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 flex items-start gap-3">
                          <AlertTriangle className="w-5 h-5 text-amber-600 mt-0.5" />
                          <div>
                            <p className="font-medium text-amber-800">P&C-koppeling incompleet</p>
                            <p className="text-sm text-amber-700">Vul onderstaande P&C metadata aan: {pcStatus.missing_fields?.join(', ')}</p>
                          </div>
                        </div>
                      )}
                      {pcStatus?.is_complete && (
                        <div className="bg-green-50 border border-green-200 rounded-lg p-4 flex items-start gap-3">
                          <CheckCircle2 className="w-5 h-5 text-green-600 mt-0.5" />
                          <div>
                            <p className="font-medium text-green-800">P&C-koppeling compleet</p>
                            <p className="text-sm text-green-700">Dit project is volledig gekoppeld aan de gemeentelijke P&C-structuur.</p>
                          </div>
                        </div>
                      )}

                      {/* Basic Project Info */}
                      <div className="grid grid-cols-2 gap-4">
                        <div><Label>Titel</Label><p className="font-medium mt-1">{project?.titel}</p></div>
                        <div><Label>Domein (oud)</Label><p className="font-medium mt-1">{project?.domein}</p></div>
                        <div><Label>Periode</Label><p className="font-medium mt-1">{project?.periode}</p></div>
                        <div><Label>Doelgroep(en)</Label><p className="font-medium mt-1">{project?.doelgroepen}</p></div>
                      </div>
                      <div><Label>Probleemschets</Label><p className="mt-1">{project?.probleemschets}</p></div>
                      
                      <Separator />
                      
                      {/* P&C Metadata Section */}
                      <div className="space-y-4">
                        <h3 className="font-semibold text-lg flex items-center gap-2">
                          <Building2 className="w-5 h-5 text-blue-700" />
                          Gemeentelijke P&C Koppeling
                        </h3>
                        
                        <div className="grid grid-cols-2 gap-4">
                          {/* Domain */}
                          <div className="space-y-2">
                            <Label className="flex items-center gap-1">
                              Domein <span className="text-red-500">*</span>
                            </Label>
                            <Select value={project?.domain_id || ''} onValueChange={(v) => updatePCField('domain_id', v)}>
                              <SelectTrigger data-testid="pc-domain-select">
                                <SelectValue placeholder="Selecteer domein..." />
                              </SelectTrigger>
                              <SelectContent>
                                {domains.map(d => (
                                  <SelectItem key={d.id} value={d.id}>{d.name}</SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>
                          
                          {/* Policy Field */}
                          <div className="space-y-2">
                            <Label className="flex items-center gap-1">
                              Beleidsveld <span className="text-red-500">*</span>
                            </Label>
                            <Select value={project?.policy_field_id || ''} onValueChange={(v) => updatePCField('policy_field_id', v)} disabled={!project?.domain_id}>
                              <SelectTrigger data-testid="pc-policy-field-select">
                                <SelectValue placeholder={project?.domain_id ? "Selecteer beleidsveld..." : "Kies eerst een domein"} />
                              </SelectTrigger>
                              <SelectContent>
                                {policyFields.map(pf => (
                                  <SelectItem key={pf.id} value={pf.id}>{pf.name}</SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>
                          
                          {/* Department */}
                          <div className="space-y-2">
                            <Label className="flex items-center gap-1">
                              <Users className="w-4 h-4" /> Afdeling <span className="text-red-500">*</span>
                            </Label>
                            <Select value={project?.department_id || ''} onValueChange={(v) => updatePCField('department_id', v)}>
                              <SelectTrigger data-testid="pc-department-select">
                                <SelectValue placeholder="Selecteer afdeling..." />
                              </SelectTrigger>
                              <SelectContent>
                                {departments.map(d => (
                                  <SelectItem key={d.id} value={d.id}>{d.name}</SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>
                          
                          {/* Team (optional) */}
                          <div className="space-y-2">
                            <Label>Team (optioneel)</Label>
                            <Select value={project?.team_id || ''} onValueChange={(v) => updatePCField('team_id', v)} disabled={!project?.department_id}>
                              <SelectTrigger data-testid="pc-team-select">
                                <SelectValue placeholder={project?.department_id ? "Selecteer team..." : "Kies eerst een afdeling"} />
                              </SelectTrigger>
                              <SelectContent>
                                {teams.map(t => (
                                  <SelectItem key={t.id} value={t.id}>{t.name}</SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>
                          
                          {/* Program */}
                          <div className="space-y-2">
                            <Label className="flex items-center gap-1">
                              <Briefcase className="w-4 h-4" /> Programma (P&C) <span className="text-red-500">*</span>
                            </Label>
                            <Select value={project?.program_id || ''} onValueChange={(v) => updatePCField('program_id', v)}>
                              <SelectTrigger data-testid="pc-program-select">
                                <SelectValue placeholder="Selecteer programma..." />
                              </SelectTrigger>
                              <SelectContent>
                                {programs.map(p => (
                                  <SelectItem key={p.id} value={p.id}>{p.code ? `${p.code}: ` : ''}{p.name}</SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>
                          
                          {/* SubProgram (optional) */}
                          <div className="space-y-2">
                            <Label>Subprogramma (optioneel)</Label>
                            <Select value={project?.subprogram_id || ''} onValueChange={(v) => updatePCField('subprogram_id', v)} disabled={!project?.program_id}>
                              <SelectTrigger data-testid="pc-subprogram-select">
                                <SelectValue placeholder={project?.program_id ? "Selecteer subprogramma..." : "Kies eerst een programma"} />
                              </SelectTrigger>
                              <SelectContent>
                                {subPrograms.map(sp => (
                                  <SelectItem key={sp.id} value={sp.id}>{sp.code ? `${sp.code}: ` : ''}{sp.name}</SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>
                          
                          {/* P&C Year */}
                          <div className="space-y-2">
                            <Label>P&C Jaar</Label>
                            <Select value={String(project?.pc_year || '')} onValueChange={(v) => updatePCField('pc_year', parseInt(v))}>
                              <SelectTrigger data-testid="pc-year-select">
                                <SelectValue placeholder="Selecteer jaar..." />
                              </SelectTrigger>
                              <SelectContent>
                                {[2024, 2025, 2026, 2027, 2028].map(y => (
                                  <SelectItem key={y} value={String(y)}>{y}</SelectItem>
                                ))}
                              </SelectContent>
                            </Select>
                          </div>
                          
                          {/* P&C Type */}
                          <div className="space-y-2">
                            <Label>Type document</Label>
                            <Select value={project?.pc_type || ''} onValueChange={(v) => updatePCField('pc_type', v)}>
                              <SelectTrigger data-testid="pc-type-select">
                                <SelectValue placeholder="Selecteer type..." />
                              </SelectTrigger>
                              <SelectContent>
                                <SelectItem value="begroting">Begroting</SelectItem>
                                <SelectItem value="jaarplan">Jaarplan</SelectItem>
                                <SelectItem value="programma">Programmaplan</SelectItem>
                                <SelectItem value="project">Projectplan</SelectItem>
                              </SelectContent>
                            </Select>
                          </div>
                        </div>
                        
                        {/* P&C Filled Info Display */}
                        {pcStatus?.filled_info && Object.keys(pcStatus.filled_info).length > 0 && (
                          <div className="bg-slate-50 rounded-lg p-4 mt-4">
                            <h4 className="text-sm font-medium text-slate-700 mb-2">Huidige P&C koppeling:</h4>
                            <div className="grid grid-cols-3 gap-2 text-sm">
                              {pcStatus.filled_info.domain && <div><span className="text-slate-500">Domein:</span> {pcStatus.filled_info.domain}</div>}
                              {pcStatus.filled_info.policy_field && <div><span className="text-slate-500">Beleidsveld:</span> {pcStatus.filled_info.policy_field}</div>}
                              {pcStatus.filled_info.department && <div><span className="text-slate-500">Afdeling:</span> {pcStatus.filled_info.department}</div>}
                              {pcStatus.filled_info.team && <div><span className="text-slate-500">Team:</span> {pcStatus.filled_info.team}</div>}
                              {pcStatus.filled_info.program && <div><span className="text-slate-500">Programma:</span> {pcStatus.filled_info.program}</div>}
                              {pcStatus.filled_info.subprogram && <div><span className="text-slate-500">Subprogramma:</span> {pcStatus.filled_info.subprogram}</div>}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {/* Step B: Ambitie */}
                  {currentStep === 2 && (
                    <div className="space-y-4">
                      <div className="flex items-center justify-between">
                        <Label htmlFor="ambitie">Ambitie</Label>
                        <Tooltip><TooltipTrigger asChild><Button variant="ghost" size="sm" className="h-6"><HelpCircle className="w-4 h-4 text-slate-400" /></Button></TooltipTrigger>
                          <TooltipContent className="max-w-xs"><p className="text-sm"><strong>Voorbeeld:</strong> {STEP_HINTS.B?.example}</p></TooltipContent>
                        </Tooltip>
                      </div>
                      <Textarea id="ambitie" placeholder="Beschrijf hier de ambitie..." value={ambitie} onChange={(e) => setAmbitie(e.target.value)} rows={8} data-testid="ambitie-textarea" />
                      <p className="text-xs text-slate-400">{ambitie.length} tekens</p>
                    </div>
                  )}

                  {/* Step C: Outcomes */}
                  {currentStep === 3 && (
                    <div className="space-y-4">
                      {outcomes.map((o, idx) => (
                        <Card key={o.id} className="bg-slate-50">
                          <CardContent className="p-4">
                            <div className="flex items-start justify-between">
                              <div>
                                <Badge variant="outline" className="mb-2">Outcome {idx + 1}</Badge>
                                <p className="font-medium">{o.statement}</p>
                                <p className="text-sm text-slate-500 mt-1">Doelgroep: {o.doelgroep} | Termijn: {o.termijn}</p>
                              </div>
                              <Button variant="ghost" size="icon" onClick={() => deleteOutcome(o.id)} className="text-red-500"><Trash2 className="w-4 h-4" /></Button>
                            </div>
                          </CardContent>
                        </Card>
                      ))}
                      {outcomes.length < 3 && (
                        <Card className="border-dashed">
                          <CardContent className="p-4 space-y-3">
                            <Label>Nieuwe Outcome</Label>
                            <Textarea placeholder="Voor [doelgroep] is [situatie] binnen [termijn] [meetbaar anders]" value={newOutcome.statement} onChange={(e) => setNewOutcome({...newOutcome, statement: e.target.value})} rows={2} data-testid="outcome-statement-input" />
                            <div className="grid grid-cols-2 gap-3">
                              <Input placeholder="Doelgroep" value={newOutcome.doelgroep} onChange={(e) => setNewOutcome({...newOutcome, doelgroep: e.target.value})} />
                              <Input placeholder="Termijn" value={newOutcome.termijn} onChange={(e) => setNewOutcome({...newOutcome, termijn: e.target.value})} />
                            </div>
                            <Button onClick={addOutcome} className="bg-blue-900 hover:bg-blue-800" data-testid="add-outcome-btn"><Plus className="w-4 h-4 mr-2" />Toevoegen</Button>
                          </CardContent>
                        </Card>
                      )}
                    </div>
                  )}

                  {/* Step D: Strategic Goals */}
                  {currentStep === 4 && (
                    <div className="space-y-4">
                      {outcomes.length === 0 ? (
                        <p className="text-center text-slate-500 py-8">Voeg eerst outcomes toe in stap 3</p>
                      ) : outcomes.map((o) => (
                        <Card key={o.id}>
                          <CardHeader className="pb-2"><CardTitle className="text-base">{o.statement}</CardTitle></CardHeader>
                          <CardContent className="space-y-2">
                            {(strategicGoals[o.id] || []).map((g, idx) => (
                              <div key={g.id} className="flex items-center justify-between p-2 bg-slate-50 rounded">
                                <span className="text-sm"><Badge variant="outline" className="mr-2">{idx + 1}</Badge>{g.statement}</span>
                                <Button variant="ghost" size="icon" onClick={() => deleteStrategicGoal(g.id, o.id)} className="h-7 w-7 text-red-500"><Trash2 className="w-3 h-3" /></Button>
                              </div>
                            ))}
                            {(strategicGoals[o.id]?.length || 0) < 7 && (
                              <div className="flex gap-2">
                                <Input placeholder="Nieuw strategisch doel..." value={newGoal[o.id] || ''} onChange={(e) => setNewGoal({...newGoal, [o.id]: e.target.value})} />
                                <Button onClick={() => addStrategicGoal(o.id)} className="bg-blue-900 hover:bg-blue-800"><Plus className="w-4 h-4" /></Button>
                              </div>
                            )}
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  )}

                  {/* Step E: Mechanisms */}
                  {currentStep === 5 && (
                    <div className="space-y-4">
                      {getAllStrategicGoals().length === 0 ? (
                        <p className="text-center text-slate-500 py-8">Voeg eerst strategische doelen toe in stap 4</p>
                      ) : getAllStrategicGoals().map((g) => (
                        <Card key={g.id}>
                          <CardHeader className="pb-2"><CardTitle className="text-base">{g.statement}</CardTitle></CardHeader>
                          <CardContent className="space-y-3">
                            {(mechanisms[g.id] || []).map((m) => (
                              <div key={m.id} className="p-3 bg-slate-50 rounded">
                                <div className="flex items-start justify-between">
                                  <div>
                                    <p className="font-medium text-sm">{m.statement}</p>
                                    {m.assumptions && <p className="text-xs text-slate-500 mt-1">Aannames: {m.assumptions}</p>}
                                    {m.risks && <p className="text-xs text-orange-600 mt-1">Risico's: {m.risks}</p>}
                                  </div>
                                  <Button variant="ghost" size="icon" onClick={() => deleteMechanism(m.id, g.id)} className="h-7 w-7 text-red-500"><Trash2 className="w-3 h-3" /></Button>
                                </div>
                              </div>
                            ))}
                            <div className="space-y-2 pt-2 border-t">
                              <Input placeholder="Mechanisme: waarom werkt dit?" value={newMechanism[g.id]?.statement || ''} onChange={(e) => setNewMechanism({...newMechanism, [g.id]: {...(newMechanism[g.id] || {}), statement: e.target.value}})} />
                              <div className="grid grid-cols-2 gap-2">
                                <Input placeholder="Aannames (optioneel)" value={newMechanism[g.id]?.assumptions || ''} onChange={(e) => setNewMechanism({...newMechanism, [g.id]: {...(newMechanism[g.id] || {}), assumptions: e.target.value}})} />
                                <Input placeholder="Risico's (optioneel)" value={newMechanism[g.id]?.risks || ''} onChange={(e) => setNewMechanism({...newMechanism, [g.id]: {...(newMechanism[g.id] || {}), risks: e.target.value}})} />
                              </div>
                              <Button onClick={() => addMechanism(g.id)} size="sm" className="bg-blue-900 hover:bg-blue-800"><Plus className="w-4 h-4 mr-1" />Mechanisme</Button>
                            </div>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  )}

                  {/* Step F: Year Goals */}
                  {currentStep === 6 && (
                    <div className="space-y-4">
                      {getAllStrategicGoals().length === 0 ? (
                        <p className="text-center text-slate-500 py-8">Voeg eerst strategische doelen toe</p>
                      ) : getAllStrategicGoals().map((g) => (
                        <Card key={g.id}>
                          <CardHeader className="pb-2"><CardTitle className="text-base">{g.statement}</CardTitle></CardHeader>
                          <CardContent className="space-y-3">
                            {(yearGoals[g.id] || []).map((yg) => (
                              <div key={yg.id} className="flex items-center justify-between p-2 bg-slate-50 rounded">
                                <span className="text-sm"><Badge variant="outline" className="mr-2">{yg.year}</Badge>{yg.statement}</span>
                                <Button variant="ghost" size="icon" onClick={() => deleteYearGoal(yg.id, g.id)} className="h-7 w-7 text-red-500"><Trash2 className="w-3 h-3" /></Button>
                              </div>
                            ))}
                            <div className="flex gap-2 pt-2 border-t">
                              <Input placeholder="Jaardoel..." value={newYearGoal[g.id]?.statement || ''} onChange={(e) => setNewYearGoal({...newYearGoal, [g.id]: {...(newYearGoal[g.id] || {}), statement: e.target.value}})} className="flex-1" />
                              <Input type="number" placeholder="Jaar" value={newYearGoal[g.id]?.year || new Date().getFullYear()} onChange={(e) => setNewYearGoal({...newYearGoal, [g.id]: {...(newYearGoal[g.id] || {}), year: e.target.value}})} className="w-24" />
                              <Button onClick={() => addYearGoal(g.id)} className="bg-blue-900 hover:bg-blue-800"><Plus className="w-4 h-4" /></Button>
                            </div>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  )}

                  {/* Step G: Interventions */}
                  {currentStep === 7 && (
                    <div className="space-y-4">
                      {getAllYearGoals().length === 0 ? (
                        <p className="text-center text-slate-500 py-8">Voeg eerst jaardoelen toe in stap 6</p>
                      ) : getAllYearGoals().map((yg) => (
                        <Card key={yg.id}>
                          <CardHeader className="pb-2"><CardTitle className="text-base"><Badge variant="outline" className="mr-2">{yg.year}</Badge>{yg.statement}</CardTitle></CardHeader>
                          <CardContent className="space-y-3">
                            {(interventions[yg.id] || []).map((inv) => (
                              <div key={inv.id} className="p-3 bg-slate-50 rounded">
                                <div className="flex items-start justify-between">
                                  <div>
                                    <p className="font-medium text-sm">{inv.statement}</p>
                                    <div className="flex gap-3 text-xs text-slate-500 mt-1">
                                      {inv.owner && <span>Eigenaar: {inv.owner}</span>}
                                      {inv.timeline && <span>Tijdlijn: {inv.timeline}</span>}
                                      {inv.budget_tag && <span>Budget: {inv.budget_tag}</span>}
                                    </div>
                                  </div>
                                  <Button variant="ghost" size="icon" onClick={() => deleteIntervention(inv.id, yg.id)} className="h-7 w-7 text-red-500"><Trash2 className="w-3 h-3" /></Button>
                                </div>
                              </div>
                            ))}
                            <div className="space-y-2 pt-2 border-t">
                              <Input placeholder="Interventie/activiteit..." value={newIntervention[yg.id]?.statement || ''} onChange={(e) => setNewIntervention({...newIntervention, [yg.id]: {...(newIntervention[yg.id] || {}), statement: e.target.value}})} />
                              <div className="grid grid-cols-3 gap-2">
                                <Input placeholder="Eigenaar" value={newIntervention[yg.id]?.owner || ''} onChange={(e) => setNewIntervention({...newIntervention, [yg.id]: {...(newIntervention[yg.id] || {}), owner: e.target.value}})} />
                                <Input placeholder="Tijdlijn (Q1-Q2)" value={newIntervention[yg.id]?.timeline || ''} onChange={(e) => setNewIntervention({...newIntervention, [yg.id]: {...(newIntervention[yg.id] || {}), timeline: e.target.value}})} />
                                <Input placeholder="Budget tag" value={newIntervention[yg.id]?.budget_tag || ''} onChange={(e) => setNewIntervention({...newIntervention, [yg.id]: {...(newIntervention[yg.id] || {}), budget_tag: e.target.value}})} />
                              </div>
                              <Button onClick={() => addIntervention(yg.id)} size="sm" className="bg-blue-900 hover:bg-blue-800"><Plus className="w-4 h-4 mr-1" />Interventie</Button>
                            </div>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  )}

                  {/* Step H: Indicators */}
                  {currentStep === 8 && (
                    <div className="space-y-4">
                      {getAllYearGoals().length === 0 ? (
                        <p className="text-center text-slate-500 py-8">Voeg eerst jaardoelen toe in stap 6</p>
                      ) : getAllYearGoals().map((yg) => (
                        <Card key={yg.id}>
                          <CardHeader className="pb-2"><CardTitle className="text-base"><Badge variant="outline" className="mr-2">{yg.year}</Badge>{yg.statement}</CardTitle></CardHeader>
                          <CardContent className="space-y-3">
                            {(indicators[yg.id] || []).map((ind) => (
                              <div key={ind.id} className="p-3 bg-slate-50 rounded">
                                <div className="flex items-start justify-between">
                                  <div>
                                    <div className="flex items-center gap-2 mb-1">
                                      <Badge variant="outline" className={cn(ind.indicator_type === 'outcome' && 'bg-emerald-50', ind.indicator_type === 'output' && 'bg-blue-50', ind.indicator_type === 'financial' && 'bg-amber-50')}>{ind.indicator_type}</Badge>
                                      <span className="font-medium text-sm">{ind.definition}</span>
                                    </div>
                                    <div className="flex gap-3 text-xs text-slate-500">
                                      {ind.unit && <span>Eenheid: {ind.unit}</span>}
                                      {ind.source && <span>Bron: {ind.source}</span>}
                                      {ind.frequency && <span>Frequentie: {ind.frequency}</span>}
                                      {ind.owner && <span>Eigenaar: {ind.owner}</span>}
                                    </div>
                                  </div>
                                  <Button variant="ghost" size="icon" onClick={() => deleteIndicator(ind.id, yg.id)} className="h-7 w-7 text-red-500"><Trash2 className="w-3 h-3" /></Button>
                                </div>
                              </div>
                            ))}
                            <div className="space-y-2 pt-2 border-t">
                              <div className="flex gap-2">
                                <Select value={newIndicator[yg.id]?.indicator_type || ''} onValueChange={(v) => setNewIndicator({...newIndicator, [yg.id]: {...(newIndicator[yg.id] || {}), indicator_type: v}})}>
                                  <SelectTrigger className="w-32"><SelectValue placeholder="Type" /></SelectTrigger>
                                  <SelectContent>
                                    <SelectItem value="outcome">Outcome</SelectItem>
                                    <SelectItem value="output">Output</SelectItem>
                                    <SelectItem value="financial">Financieel</SelectItem>
                                  </SelectContent>
                                </Select>
                                <Input placeholder="Definitie indicator..." value={newIndicator[yg.id]?.definition || ''} onChange={(e) => setNewIndicator({...newIndicator, [yg.id]: {...(newIndicator[yg.id] || {}), definition: e.target.value}})} className="flex-1" />
                              </div>
                              <div className="grid grid-cols-4 gap-2">
                                <Input placeholder="Eenheid" value={newIndicator[yg.id]?.unit || ''} onChange={(e) => setNewIndicator({...newIndicator, [yg.id]: {...(newIndicator[yg.id] || {}), unit: e.target.value}})} />
                                <Input placeholder="Bron" value={newIndicator[yg.id]?.source || ''} onChange={(e) => setNewIndicator({...newIndicator, [yg.id]: {...(newIndicator[yg.id] || {}), source: e.target.value}})} />
                                <Input placeholder="Frequentie" value={newIndicator[yg.id]?.frequency || ''} onChange={(e) => setNewIndicator({...newIndicator, [yg.id]: {...(newIndicator[yg.id] || {}), frequency: e.target.value}})} />
                                <Input placeholder="Eigenaar" value={newIndicator[yg.id]?.owner || ''} onChange={(e) => setNewIndicator({...newIndicator, [yg.id]: {...(newIndicator[yg.id] || {}), owner: e.target.value}})} />
                              </div>
                              <Button onClick={() => addIndicator(yg.id)} size="sm" className="bg-blue-900 hover:bg-blue-800"><Plus className="w-4 h-4 mr-1" />Indicator</Button>
                            </div>
                          </CardContent>
                        </Card>
                      ))}
                    </div>
                  )}

                  {/* Step J: Open Points - NOW STEP 9 */}
                  {currentStep === 9 && (
                    <div className="space-y-4">
                      {/* Show only OPEN points - resolved/accepted are hidden */}
                      {openPoints.filter(p => p.status === 'open').length === 0 ? (
                        <div className="text-center py-8">
                          <CheckCircle2 className="w-12 h-12 mx-auto mb-2 text-emerald-500" />
                          <p className="text-lg font-medium">Alle open punten zijn afgehandeld</p>
                          <p className="text-sm text-slate-500 mb-4">U kunt doorgaan naar de laatste stap: Genereren.</p>
                          <Button onClick={() => updateStep(10)} className="bg-blue-900 hover:bg-blue-800">
                            <Sparkles className="w-4 h-4 mr-2" />Naar Genereren
                          </Button>
                        </div>
                      ) : (
                        <>
                          <div className="flex items-center justify-between mb-2">
                            <p className="text-sm text-slate-600">
                              {openPoints.filter(p => p.status === 'open').length} open punt(en) nog te verwerken
                            </p>
                            <Badge variant="outline" className="bg-emerald-50 text-emerald-700">
                              {openPoints.filter(p => p.status !== 'open').length} afgehandeld
                            </Badge>
                          </div>
                          {openPoints.filter(p => p.status === 'open').map((point) => (
                            <Card key={point.id} className="border-orange-200 bg-orange-50/50 animate-fade-in">
                              <CardContent className="p-4">
                                <div className="flex items-center gap-2 mb-2">
                                  <Badge variant="outline" className={cn(point.severity === 'HIGH' && 'bg-red-100 text-red-700', point.severity === 'MEDIUM' && 'bg-orange-100 text-orange-700', point.severity === 'LOW' && 'bg-blue-100 text-blue-700')}>{point.severity}</Badge>
                                  <Badge variant="outline">{point.step_key}</Badge>
                                </div>
                                <p className="font-medium">{point.title}</p>
                                <p className="text-sm text-slate-600 mt-1">{point.question}</p>
                                <div className="mt-4 space-y-2">
                                  <Textarea placeholder={point.severity === 'HIGH' ? "Verplicht: geef een motivatie..." : "Optioneel: voeg een toelichting toe..."} id={`res-${point.id}`} rows={2} />
                                  <div className="flex gap-2">
                                    <Button size="sm" onClick={() => updateOpenPoint(point.id, 'resolved', document.getElementById(`res-${point.id}`)?.value)} className="bg-emerald-600 hover:bg-emerald-700">
                                      <Check className="w-4 h-4 mr-1" />Oplossen
                                    </Button>
                                    <Button size="sm" variant="outline" onClick={() => updateOpenPoint(point.id, 'accepted', document.getElementById(`res-${point.id}`)?.value)}>
                                      Bewust accepteren
                                    </Button>
                                  </div>
                                </div>
                              </CardContent>
                            </Card>
                          ))}
                        </>
                      )}
                    </div>
                  )}

                  {/* Step I: Generate - NOW STEP 10 (LAST) */}
                  {currentStep === 10 && (
                    <div className="space-y-6 text-center py-8">
                      <Sparkles className="w-16 h-16 text-blue-900 mx-auto" />
                      <h3 className="text-xl font-semibold">Generate Center</h3>
                      <p className="text-slate-600 max-w-md mx-auto">
                        Genereer meerdere outputs voor uw doelenboom: managementsamenvatting, begrotingstekst, projectplan, Excel-matrix en visualisaties.
                      </p>
                      
                      {/* Status Summary */}
                      <div className="flex justify-center gap-4 py-4">
                        <div className="text-center">
                          <div className="text-2xl font-bold text-blue-900">{outcomes.length}</div>
                          <div className="text-xs text-slate-500">Outcomes</div>
                        </div>
                        <div className="text-center">
                          <div className="text-2xl font-bold text-purple-900">{Object.values(strategicGoals).flat().length}</div>
                          <div className="text-xs text-slate-500">Strat. Doelen</div>
                        </div>
                        <div className="text-center">
                          <div className={`text-2xl font-bold ${openPoints.filter(p => p.status === 'open').length > 0 ? 'text-amber-600' : 'text-green-600'}`}>
                            {openPoints.filter(p => p.status === 'open').length}
                          </div>
                          <div className="text-xs text-slate-500">Open Punten</div>
                        </div>
                      </div>
                      
                      {/* Open Points Warning */}
                      {openPoints.filter(p => p.status === 'open').length > 0 && (
                        <div className="bg-amber-50 border border-amber-200 rounded-lg p-4 text-left max-w-md mx-auto">
                          <div className="flex items-center gap-2 text-amber-700 mb-2">
                            <AlertTriangle className="w-5 h-5" />
                            <span className="font-semibold">{openPoints.filter(p => p.status === 'open').length} open punten</span>
                          </div>
                          <p className="text-sm text-amber-600">U kunt gewoon genereren. Open punten worden zichtbaar meegenomen in de output.</p>
                          <Button variant="link" onClick={() => updateStep(9)} className="text-amber-700 p-0 h-auto mt-1">
                            → Ga naar Open Punten
                          </Button>
                        </div>
                      )}
                      
                      {/* Action Buttons */}
                      <div className="flex flex-col items-center gap-4 pt-4">
                        <Button 
                          onClick={() => navigate(`/generate/${projectId}`)} 
                          className="bg-blue-900 hover:bg-blue-800" 
                          size="lg"
                          data-testid="open-generate-center-btn"
                        >
                          <Sparkles className="w-4 h-4 mr-2" />
                          Open Generate Center
                        </Button>
                        
                        <div className="flex gap-3">
                          <Button variant="outline" onClick={exportJson}>
                            <FileJson className="w-4 h-4 mr-2" />Export JSON
                          </Button>
                          <Button variant="outline" onClick={exportPdf}>
                            <Download className="w-4 h-4 mr-2" />Export Basis PDF
                          </Button>
                        </div>
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Navigation with Step Complete button */}
              <div className="flex items-center justify-between mt-6">
                <Button variant="outline" onClick={() => updateStep(currentStep - 1)} disabled={currentStep === 1}>
                  <ArrowLeft className="w-4 h-4 mr-2" />Terug
                </Button>
                
                <div className="flex items-center gap-2">
                  {/* Step Complete/Ready button for steps 1-8 */}
                  {currentStep <= 8 && (
                    completedSteps[getCurrentStepKey()] ? (
                      <Button variant="outline" onClick={() => reopenStep(getCurrentStepKey())} className="text-emerald-700 border-emerald-300 hover:bg-emerald-50">
                        <Lock className="w-4 h-4 mr-2" />Heropenen
                      </Button>
                    ) : (
                      <Button onClick={() => markStepCompleted(getCurrentStepKey())} className="bg-emerald-600 hover:bg-emerald-700">
                        <CheckCheck className="w-4 h-4 mr-2" />Stap Afronden
                      </Button>
                    )
                  )}
                </div>
                
                <Button onClick={handleNext} disabled={currentStep === STEPS.length} className="bg-blue-900 hover:bg-blue-800">
                  Volgende<ArrowRight className="w-4 h-4 ml-2" />
                </Button>
              </div>
            </div>

            {/* AI Panel */}
            {currentStepObj?.hasAI && (
              <div className="lg:w-1/3">
                <Card className="sticky top-32">
                  <CardHeader className="pb-3">
                    <CardTitle className="flex items-center gap-2 text-lg"><Sparkles className="w-5 h-5 text-blue-900" />AI Feedback</CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="flex gap-2 mb-4">
                      <Button variant="outline" size="sm" onClick={getAICoach} disabled={aiLoading} className="flex-1"><Wand2 className="w-4 h-4 mr-1" />Coach</Button>
                      <Button variant="outline" size="sm" onClick={getAIValidation} disabled={aiLoading} className="flex-1"><ShieldCheck className="w-4 h-4 mr-1" />Valideer</Button>
                    </div>
                    <Tabs value={activeAITab} onValueChange={setActiveAITab}>
                      <TabsList className="w-full"><TabsTrigger value="coach" className="flex-1">Coach</TabsTrigger><TabsTrigger value="validation" className="flex-1">Validatie</TabsTrigger></TabsList>
                      
                      {/* COACH TAB */}
                      <TabsContent value="coach" className="mt-4">
                        <ScrollArea className="h-[400px] pr-2">
                          {aiLoading && activeAITab === 'coach' ? <Skeleton className="h-20 w-full" /> : coachFeedback ? (
                            <div className="space-y-4">
                              {/* Samenvatting */}
                              <div className="ai-panel">
                                <p className="text-sm font-medium mb-2">Samenvatting:</p>
                                <p className="text-sm text-slate-700">{coachFeedback.summary}</p>
                              </div>
                              
                              {/* Feedback bullets */}
                              {coachFeedback.feedback?.length > 0 && (
                                <div>
                                  <p className="text-sm font-medium mb-2">Feedback:</p>
                                  <ul className="space-y-2">
                                    {coachFeedback.feedback.map((f, i) => (
                                      <li key={i} className="text-sm p-2 bg-slate-50 rounded flex items-start gap-2">
                                        <span className="text-blue-900 mt-0.5">•</span>
                                        <span className="flex-1">{f}</span>
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                              
                              {/* Suggesties - Kopieerbaar/Toepasbaar */}
                              {coachFeedback.rewrite_suggestions?.length > 0 && (
                                <div>
                                  <p className="text-sm font-medium mb-2">Suggesties:</p>
                                  {coachFeedback.rewrite_suggestions.map((s, i) => (
                                    <div key={i} className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg mb-2">
                                      <p className="text-sm text-slate-700 mb-3 select-all cursor-text">{s.suggested_text}</p>
                                      <div className="flex gap-2">
                                        <Button size="sm" variant="outline" onClick={() => applyRewrite(s)} className="text-emerald-700 border-emerald-300 hover:bg-emerald-100">
                                          <Wand2 className="w-3 h-3 mr-1" />Toepassen
                                        </Button>
                                        <Button size="sm" variant="ghost" onClick={() => {navigator.clipboard.writeText(s.suggested_text); toast.success('Gekopieerd!')}} className="text-slate-600">
                                          <FileText className="w-3 h-3 mr-1" />Kopiëren
                                        </Button>
                                      </div>
                                    </div>
                                  ))}
                                </div>
                              )}
                              
                              {/* Open vragen sectie */}
                              {validation?.open_points?.length > 0 && (
                                <div className="border-t pt-4 mt-4">
                                  <p className="text-sm font-medium mb-2 flex items-center gap-2">
                                    <AlertCircle className="w-4 h-4 text-orange-500" />
                                    Open Vragen ({validation.open_points.length})
                                  </p>
                                  {validation.open_points.map((op, i) => (
                                    <div key={i} className="p-3 bg-orange-50 border border-orange-200 rounded-lg mb-2">
                                      <p className="text-sm font-medium text-orange-800">{op.title}</p>
                                      <p className="text-sm text-slate-600 mt-1">{op.question}</p>
                                      <Badge variant="outline" className={cn("mt-2 text-xs", op.severity === 'HIGH' && 'bg-red-100 text-red-700', op.severity === 'MEDIUM' && 'bg-orange-100 text-orange-700', op.severity === 'LOW' && 'bg-blue-100 text-blue-700')}>{op.severity}</Badge>
                                    </div>
                                  ))}
                                </div>
                              )}
                              
                              <Button variant="ghost" size="sm" onClick={() => setCoachFeedback(null)} className="w-full mt-2">
                                <RefreshCw className="w-4 h-4 mr-2" />Wissen
                              </Button>
                            </div>
                          ) : (
                            <div className="text-center text-slate-500 py-8">
                              <Wand2 className="w-8 h-8 mx-auto mb-3 text-slate-300" />
                              <p className="text-sm">Klik op "Coach" voor begeleiding en suggesties</p>
                            </div>
                          )}
                        </ScrollArea>
                      </TabsContent>
                      
                      {/* VALIDATION TAB */}
                      <TabsContent value="validation" className="mt-4">
                        <ScrollArea className="h-[400px] pr-2">
                          {aiLoading && activeAITab === 'validation' ? <Skeleton className="h-20 w-full" /> : validation ? (
                            <div className="space-y-4">
                              {/* Score & Label */}
                              <div className={cn("p-3 rounded-lg border", getValidationLabelColor(validation.label))}>
                                <div className="flex items-center gap-2">
                                  {validation.label === 'OK' && <Check className="w-5 h-5" />}
                                  {validation.label === 'WAARSCHUWING' && <AlertTriangle className="w-5 h-5" />}
                                  {validation.label === 'BLOKKADE' && <XCircle className="w-5 h-5" />}
                                  <span className="font-semibold">{validation.label}</span>
                                  <Badge variant="outline" className="ml-auto">Score: {validation.score}</Badge>
                                </div>
                              </div>
                              
                              {/* Issues met fix suggesties */}
                              {validation.issues?.length > 0 && (
                                <div>
                                  <p className="text-sm font-medium mb-2">Aandachtspunten:</p>
                                  <div className="space-y-2">
                                    {validation.issues.map((issue, i) => (
                                      <div key={i} className="p-3 bg-slate-50 rounded-lg">
                                        <div className="flex items-center gap-2 mb-2">
                                          <Badge variant="outline" className="text-xs">{issue.type}</Badge>
                                          <Badge variant="outline" className={cn("text-xs", issue.severity === 'HIGH' && 'bg-red-50 text-red-700', issue.severity === 'MEDIUM' && 'bg-orange-50 text-orange-700', issue.severity === 'LOW' && 'bg-blue-50 text-blue-700')}>{issue.severity}</Badge>
                                        </div>
                                        <p className="text-sm text-slate-700">{issue.message}</p>
                                        {issue.fix_suggestion && (
                                          <div className="mt-2 p-2 bg-white border rounded text-xs">
                                            <p className="text-slate-500 mb-1">Suggestie:</p>
                                            <p className="text-slate-700 select-all cursor-text">{issue.fix_suggestion}</p>
                                            <Button size="sm" variant="ghost" onClick={() => {navigator.clipboard.writeText(issue.fix_suggestion); toast.success('Gekopieerd!')}} className="mt-1 h-6 text-xs">
                                              <FileText className="w-3 h-3 mr-1" />Kopiëren
                                            </Button>
                                          </div>
                                        )}
                                      </div>
                                    ))}
                                  </div>
                                </div>
                              )}
                              
                              {/* Open Vragen */}
                              {validation.open_points?.length > 0 && (
                                <div>
                                  <p className="text-sm font-medium mb-2 flex items-center gap-2">
                                    <AlertCircle className="w-4 h-4 text-orange-500" />
                                    Open Vragen ({validation.open_points.length})
                                  </p>
                                  {validation.open_points.map((op, i) => (
                                    <div key={i} className="p-3 bg-orange-50 border border-orange-200 rounded-lg mb-2">
                                      <div className="flex items-center gap-2 mb-1">
                                        <Badge variant="outline" className={cn("text-xs", op.severity === 'HIGH' && 'bg-red-100 text-red-700', op.severity === 'MEDIUM' && 'bg-orange-100 text-orange-700', op.severity === 'LOW' && 'bg-blue-100 text-blue-700')}>{op.severity}</Badge>
                                      </div>
                                      <p className="text-sm font-medium text-orange-800">{op.title}</p>
                                      <p className="text-sm text-slate-600 mt-1">{op.question}</p>
                                    </div>
                                  ))}
                                  <p className="text-xs text-slate-500 mt-2">
                                    → Ga naar stap "Open Punten" om deze vragen te beantwoorden
                                  </p>
                                </div>
                              )}
                              
                              {/* Verbeterde versie suggestie */}
                              {validation.rewritten_candidate && (
                                <div className="p-3 bg-emerald-50 border border-emerald-200 rounded-lg">
                                  <p className="text-sm font-medium text-emerald-700 mb-2">Verbeterde versie:</p>
                                  <p className="text-sm text-slate-700 select-all cursor-text">{validation.rewritten_candidate}</p>
                                  <div className="flex gap-2 mt-2">
                                    <Button size="sm" variant="outline" onClick={() => applyRewrite({suggested_text: validation.rewritten_candidate})} className="text-emerald-700 border-emerald-300">
                                      <Wand2 className="w-3 h-3 mr-1" />Toepassen
                                    </Button>
                                    <Button size="sm" variant="ghost" onClick={() => {navigator.clipboard.writeText(validation.rewritten_candidate); toast.success('Gekopieerd!')}}>
                                      <FileText className="w-3 h-3 mr-1" />Kopiëren
                                    </Button>
                                  </div>
                                </div>
                              )}
                              
                              <Button variant="ghost" size="sm" onClick={() => setValidation(null)} className="w-full mt-2">
                                <RefreshCw className="w-4 h-4 mr-2" />Wissen
                              </Button>
                            </div>
                          ) : (
                            <div className="text-center text-slate-500 py-8">
                              <ShieldCheck className="w-8 h-8 mx-auto mb-3 text-slate-300" />
                              <p className="text-sm">Klik op "Valideer" voor kwaliteitscheck</p>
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
