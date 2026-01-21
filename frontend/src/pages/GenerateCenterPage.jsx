import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { projectsAPI, generateAPI } from '../lib/api';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle, CardDescription, CardFooter } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Separator } from '../components/ui/separator';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Switch } from '../components/ui/switch';
import { Label } from '../components/ui/label';
import { ScrollArea } from '../components/ui/scroll-area';
import { Progress } from '../components/ui/progress';
import { 
  ArrowLeft, FileText, FileSpreadsheet, Download, Eye, 
  Loader2, CheckCircle2, AlertTriangle, XCircle, Sparkles,
  Building2, Users, Target, BarChart3, TreeDeciduous,
  FileJson, FileType, Image, RefreshCw, Zap
} from 'lucide-react';
import { toast } from 'sonner';

const OUTPUT_TYPES = [
  {
    id: 'management_summary',
    name: 'Managementsamenvatting',
    description: 'Compact overzicht voor MT/College/Raad (max 2 pagina\'s)',
    icon: FileText,
    color: 'bg-blue-500',
    formats: ['pdf', 'docx', 'json'],
    audience: ['mt_college_raad', 'intern'],
    priority: 'P0'
  },
  {
    id: 'budget_policy_text',
    name: 'Beleidsstuk voor Begroting',
    description: 'P&C-proof tekst voor Programmabegroting of Jaarstukken',
    icon: Building2,
    color: 'bg-green-500',
    formats: ['pdf', 'docx', 'json'],
    audience: ['mt_college_raad', 'intern'],
    priority: 'P0'
  },
  {
    id: 'project_program_plan',
    name: 'Project-/Programmaplan',
    description: 'Uitvoeringsdocument met planning, governance en deliverables',
    icon: Target,
    color: 'bg-purple-500',
    formats: ['pdf', 'docx', 'json'],
    audience: ['intern', 'uitvoering'],
    priority: 'P1'
  },
  {
    id: 'goal_tree_matrix',
    name: 'Doelenboom Excel-matrix',
    description: 'Stuurmatrix voor controllers/BI met tabbladen',
    icon: FileSpreadsheet,
    color: 'bg-orange-500',
    formats: ['xlsx', 'json'],
    audience: ['intern', 'uitvoering'],
    priority: 'P1'
  },
  {
    id: 'goal_tree_visual',
    name: 'Visualisatie Doelenboom',
    description: 'Grafische weergave van de doelenboom',
    icon: TreeDeciduous,
    color: 'bg-teal-500',
    formats: ['svg', 'png', 'json'],
    audience: ['mt_college_raad', 'intern', 'uitvoering'],
    priority: 'P2'
  }
];

const DETAIL_LEVELS = [
  { value: 'kort', label: 'Kort', description: 'Beknopt, alleen kernpunten' },
  { value: 'standaard', label: 'Standaard', description: 'Evenwichtig, gangbare omvang' },
  { value: 'uitgebreid', label: 'Uitgebreid', description: 'Volledig, alle details' }
];

const AUDIENCES = [
  { value: 'mt_college_raad', label: 'MT / College / Raad', description: 'Bestuurlijk niveau' },
  { value: 'intern', label: 'Interne sturing', description: 'Management en beleid' },
  { value: 'uitvoering', label: 'Uitvoeringsorganisatie', description: 'Projectteams en uitvoerders' }
];

export default function GenerateCenterPage() {
  const { projectId } = useParams();
  const navigate = useNavigate();
  
  const [project, setProject] = useState(null);
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [generatedOutputs, setGeneratedOutputs] = useState({});
  
  // Selection state
  const [selectedOutputs, setSelectedOutputs] = useState({
    management_summary: true,
    budget_policy_text: true,
    project_program_plan: false,
    goal_tree_matrix: false,
    goal_tree_visual: false
  });
  
  // Settings state
  const [detailLevel, setDetailLevel] = useState('standaard');
  const [tone, setTone] = useState('B2');
  const [audience, setAudience] = useState('mt_college_raad');
  
  // Preview state
  const [activePreview, setActivePreview] = useState(null);

  useEffect(() => {
    loadData();
  }, [projectId]);

  const loadData = async () => {
    setLoading(true);
    try {
      const [projectRes, statusRes] = await Promise.all([
        projectsAPI.getOne(projectId),
        generateAPI.getStatus(projectId)
      ]);
      setProject(projectRes.data);
      setStatus(statusRes.data);
    } catch (error) {
      console.error('Failed to load data:', error);
      toast.error('Kon projectgegevens niet laden');
    } finally {
      setLoading(false);
    }
  };

  const handleToggleOutput = (outputId) => {
    setSelectedOutputs(prev => ({
      ...prev,
      [outputId]: !prev[outputId]
    }));
  };

  const handleGenerate = async () => {
    const selected = Object.entries(selectedOutputs)
      .filter(([_, enabled]) => enabled)
      .map(([id]) => id);
    
    if (selected.length === 0) {
      toast.error('Selecteer minimaal één output');
      return;
    }
    
    setGenerating(true);
    try {
      const response = await generateAPI.generateMulti({
        project_id: projectId,
        output_types: selected,
        detail_level: detailLevel,
        tone: tone,
        audience: audience
      });
      
      setGeneratedOutputs(response.data.outputs || {});
      toast.success(`${selected.length} output(s) gegenereerd`);
      
      // Auto-open first preview
      if (selected.length > 0) {
        setActivePreview(selected[0]);
      }
    } catch (error) {
      console.error('Generate error:', error);
      toast.error('Genereren mislukt');
    } finally {
      setGenerating(false);
    }
  };

  const handleExport = async (outputType, format) => {
    try {
      toast.info(`Exporteren als ${format.toUpperCase()}...`);
      
      let response;
      if (format === 'xlsx') {
        response = await generateAPI.exportXlsx(projectId);
      } else if (format === 'pdf') {
        response = await generateAPI.exportPdf(projectId, outputType);
      } else if (format === 'docx') {
        response = await generateAPI.exportDocx(projectId, outputType);
      } else {
        response = await generateAPI.exportOutput(projectId, outputType, format);
      }
      
      if (format === 'json') {
        // Download JSON
        const blob = new Blob([JSON.stringify(response.data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${project?.titel?.substring(0, 30) || 'output'}_${outputType}.json`;
        a.click();
        URL.revokeObjectURL(url);
      } else {
        // Download blob
        const url = URL.createObjectURL(response.data);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${project?.titel?.substring(0, 30) || 'output'}_${outputType}.${format}`;
        a.click();
        URL.revokeObjectURL(url);
      }
      
      toast.success(`${format.toUpperCase()} gedownload`);
    } catch (error) {
      console.error('Export error:', error);
      toast.error('Export mislukt');
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'OK': return 'bg-green-500';
      case 'WAARSCHUWING': return 'bg-amber-500';
      case 'BLOKKADE': return 'bg-red-500';
      default: return 'bg-gray-500';
    }
  };

  const getFormatIcon = (format) => {
    switch (format) {
      case 'pdf': return FileText;
      case 'docx': return FileType;
      case 'xlsx': return FileSpreadsheet;
      case 'json': return FileJson;
      case 'svg': 
      case 'png': return Image;
      default: return Download;
    }
  };

  const selectedCount = Object.values(selectedOutputs).filter(Boolean).length;

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-sky-50 to-slate-100 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-900" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-sky-50 to-slate-100">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 shadow-sm">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button variant="ghost" size="icon" onClick={() => navigate(`/wizard/${projectId}`)} data-testid="back-to-wizard">
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div>
              <h1 className="text-xl font-bold text-blue-900 flex items-center gap-2">
                <Sparkles className="w-6 h-6" />
                Generate Center
              </h1>
              <p className="text-sm text-slate-500">{project?.titel}</p>
            </div>
          </div>
          
          {/* Status Badge */}
          {status && (
            <div className="flex items-center gap-3">
              <Badge className={`${getStatusColor(status.status)} text-white`}>
                {status.status}
              </Badge>
              <span className="text-sm text-slate-600">{status.message}</span>
            </div>
          )}
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-6 py-6">
        {/* Quick Stats */}
        {status?.details && (
          <div className="grid grid-cols-6 gap-3 mb-6">
            <Card className="bg-white">
              <CardContent className="p-3 text-center">
                <div className="text-lg font-bold text-blue-900">{status.details.outcomes_count}</div>
                <div className="text-xs text-slate-500">Outcomes</div>
              </CardContent>
            </Card>
            <Card className="bg-white">
              <CardContent className="p-3 text-center">
                <div className="text-lg font-bold text-purple-900">{status.details.strategic_goals_count}</div>
                <div className="text-xs text-slate-500">Strat. Doelen</div>
              </CardContent>
            </Card>
            <Card className="bg-white">
              <CardContent className="p-3 text-center">
                <div className="text-lg font-bold text-orange-900">{status.details.year_goals_count}</div>
                <div className="text-xs text-slate-500">Jaardoelen</div>
              </CardContent>
            </Card>
            <Card className="bg-white">
              <CardContent className="p-3 text-center">
                <div className="text-lg font-bold text-green-900">{status.details.interventions_count}</div>
                <div className="text-xs text-slate-500">Interventies</div>
              </CardContent>
            </Card>
            <Card className="bg-white">
              <CardContent className="p-3 text-center">
                <div className="text-lg font-bold text-teal-900">{status.details.indicators_count}</div>
                <div className="text-xs text-slate-500">Indicatoren</div>
              </CardContent>
            </Card>
            <Card className={`${status.details.open_points_count > 0 ? 'bg-amber-50' : 'bg-green-50'}`}>
              <CardContent className="p-3 text-center">
                <div className={`text-lg font-bold ${status.details.open_points_count > 0 ? 'text-amber-900' : 'text-green-900'}`}>
                  {status.details.open_points_count}
                </div>
                <div className="text-xs text-slate-500">Open Punten</div>
              </CardContent>
            </Card>
          </div>
        )}

        <div className="grid grid-cols-3 gap-6">
          {/* Left Column: Output Selection */}
          <div className="col-span-2 space-y-4">
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Zap className="w-5 h-5 text-amber-500" />
                  Selecteer Outputs
                </CardTitle>
                <CardDescription>Kies welke documenten je wilt genereren</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {OUTPUT_TYPES.map((output) => {
                  const Icon = output.icon;
                  const isSelected = selectedOutputs[output.id];
                  const generated = generatedOutputs[output.id];
                  
                  return (
                    <div
                      key={output.id}
                      className={`p-4 rounded-lg border-2 transition-all cursor-pointer ${
                        isSelected 
                          ? 'border-blue-500 bg-blue-50' 
                          : 'border-slate-200 bg-white hover:border-slate-300'
                      }`}
                      onClick={() => handleToggleOutput(output.id)}
                      data-testid={`output-card-${output.id}`}
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex items-start gap-3">
                          <div className={`p-2 rounded-lg ${output.color}`}>
                            <Icon className="w-5 h-5 text-white" />
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <h3 className="font-semibold text-slate-900">{output.name}</h3>
                              <Badge variant="outline" className="text-xs">{output.priority}</Badge>
                              {generated?.status === 'success' && (
                                <CheckCircle2 className="w-4 h-4 text-green-500" />
                              )}
                            </div>
                            <p className="text-sm text-slate-500">{output.description}</p>
                            <div className="flex gap-1 mt-2">
                              {output.formats.map(fmt => (
                                <Badge key={fmt} variant="secondary" className="text-xs uppercase">{fmt}</Badge>
                              ))}
                            </div>
                          </div>
                        </div>
                        <Switch checked={isSelected} onCheckedChange={() => handleToggleOutput(output.id)} />
                      </div>
                      
                      {/* Export buttons when generated */}
                      {generated?.status === 'success' && isSelected && (
                        <div className="mt-3 pt-3 border-t flex items-center gap-2">
                          <Button 
                            size="sm" 
                            variant="outline"
                            onClick={(e) => { e.stopPropagation(); setActivePreview(output.id); }}
                          >
                            <Eye className="w-4 h-4 mr-1" /> Preview
                          </Button>
                          {output.formats.map(fmt => {
                            const FormatIcon = getFormatIcon(fmt);
                            return (
                              <Button
                                key={fmt}
                                size="sm"
                                variant="outline"
                                onClick={(e) => { e.stopPropagation(); handleExport(output.id, fmt); }}
                              >
                                <FormatIcon className="w-4 h-4 mr-1" /> {fmt.toUpperCase()}
                              </Button>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  );
                })}
              </CardContent>
            </Card>
          </div>

          {/* Right Column: Settings & Preview */}
          <div className="space-y-4">
            {/* Settings */}
            <Card>
              <CardHeader>
                <CardTitle>Instellingen</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <Label>Detailniveau</Label>
                  <Select value={detailLevel} onValueChange={setDetailLevel}>
                    <SelectTrigger data-testid="detail-level-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {DETAIL_LEVELS.map(level => (
                        <SelectItem key={level.value} value={level.value}>
                          <div>
                            <div className="font-medium">{level.label}</div>
                            <div className="text-xs text-slate-500">{level.description}</div>
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                
                <div className="space-y-2">
                  <Label>Taalniveau</Label>
                  <Select value={tone} onValueChange={setTone}>
                    <SelectTrigger data-testid="tone-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem value="B1">B1 (Eenvoudig)</SelectItem>
                      <SelectItem value="B2">B2 (Standaard bestuurlijk)</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                
                <div className="space-y-2">
                  <Label>Doelgroep</Label>
                  <Select value={audience} onValueChange={setAudience}>
                    <SelectTrigger data-testid="audience-select">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {AUDIENCES.map(aud => (
                        <SelectItem key={aud.value} value={aud.value}>
                          <div>
                            <div className="font-medium">{aud.label}</div>
                            <div className="text-xs text-slate-500">{aud.description}</div>
                          </div>
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                
                <Separator />
                
                <Button 
                  className="w-full bg-blue-900 hover:bg-blue-800"
                  size="lg"
                  onClick={handleGenerate}
                  disabled={generating || selectedCount === 0}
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
                      Genereer {selectedCount} Output{selectedCount !== 1 ? 's' : ''}
                    </>
                  )}
                </Button>
              </CardContent>
            </Card>

            {/* Preview Panel */}
            {activePreview && generatedOutputs[activePreview] && (
              <Card>
                <CardHeader className="pb-2">
                  <CardTitle className="text-sm flex items-center justify-between">
                    <span>Preview: {OUTPUT_TYPES.find(o => o.id === activePreview)?.name}</span>
                    <Button variant="ghost" size="sm" onClick={() => setActivePreview(null)}>
                      <XCircle className="w-4 h-4" />
                    </Button>
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ScrollArea className="h-[400px] rounded border p-3 bg-white">
                    {generatedOutputs[activePreview]?.html ? (
                      <div 
                        className="prose prose-sm max-w-none"
                        dangerouslySetInnerHTML={{ __html: generatedOutputs[activePreview].html }}
                      />
                    ) : generatedOutputs[activePreview]?.markdown ? (
                      <pre className="text-xs whitespace-pre-wrap font-sans">
                        {generatedOutputs[activePreview].markdown}
                      </pre>
                    ) : generatedOutputs[activePreview]?.data?.mermaid ? (
                      <div className="space-y-2">
                        <p className="text-xs text-slate-500">Mermaid diagram code:</p>
                        <pre className="text-xs bg-slate-100 p-2 rounded overflow-auto">
                          {generatedOutputs[activePreview].data.mermaid}
                        </pre>
                      </div>
                    ) : (
                      <pre className="text-xs">
                        {JSON.stringify(generatedOutputs[activePreview], null, 2)}
                      </pre>
                    )}
                  </ScrollArea>
                  
                  {generatedOutputs[activePreview]?.warnings?.length > 0 && (
                    <div className="mt-2 p-2 bg-amber-50 rounded text-xs text-amber-800">
                      <AlertTriangle className="w-3 h-3 inline mr-1" />
                      {generatedOutputs[activePreview].warnings.join(', ')}
                    </div>
                  )}
                </CardContent>
              </Card>
            )}

            {/* P&C Status */}
            {status?.details && (
              <Card className={status.details.pc_complete ? 'bg-green-50' : 'bg-amber-50'}>
                <CardContent className="p-4">
                  <div className="flex items-center gap-2">
                    {status.details.pc_complete ? (
                      <CheckCircle2 className="w-5 h-5 text-green-600" />
                    ) : (
                      <AlertTriangle className="w-5 h-5 text-amber-600" />
                    )}
                    <div>
                      <div className="font-medium">
                        P&C Koppeling: {status.details.pc_complete ? 'Compleet' : 'Incompleet'}
                      </div>
                      <div className="text-xs text-slate-600">
                        {status.details.pc_complete 
                          ? 'Alle P&C metadata is ingevuld' 
                          : 'Vul de P&C metadata aan in Stap 1'}
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
