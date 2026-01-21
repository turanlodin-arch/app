import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { projectsAPI } from '../lib/api';
import { formatDateShort, getStatusColor, getDomainColor, truncate } from '../lib/utils';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '../components/ui/select';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger, DialogFooter } from '../components/ui/dialog';
import { Badge } from '../components/ui/badge';
import { Skeleton } from '../components/ui/skeleton';
import { 
  Plus, 
  LogOut, 
  TreeDeciduous, 
  FolderOpen, 
  Clock, 
  Building2,
  Search,
  MoreVertical,
  Trash2,
  ArrowRight,
  Settings
} from 'lucide-react';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuTrigger } from '../components/ui/dropdown-menu';
import { toast } from 'sonner';

const DOMAINS = ['Jeugd', 'Wmo', 'Schulden', 'BW', 'Werk', 'Onderwijs', 'Veiligheid', 'Anders'];

export default function DashboardPage() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [showNewProject, setShowNewProject] = useState(false);
  const [creating, setCreating] = useState(false);
  const [newProject, setNewProject] = useState({
    titel: '',
    domein: '',
    periode: '',
    doelgroepen: '',
    probleemschets: ''
  });

  useEffect(() => {
    loadProjects();
  }, []);

  const loadProjects = async () => {
    try {
      const response = await projectsAPI.getAll();
      setProjects(response.data);
    } catch (error) {
      toast.error('Kon projecten niet laden');
    } finally {
      setLoading(false);
    }
  };

  const handleCreateProject = async () => {
    if (!newProject.titel || !newProject.domein || !newProject.periode || !newProject.doelgroepen || !newProject.probleemschets) {
      toast.error('Vul alle verplichte velden in');
      return;
    }

    setCreating(true);
    try {
      const response = await projectsAPI.create(newProject);
      toast.success('Project aangemaakt!');
      setShowNewProject(false);
      setNewProject({ titel: '', domein: '', periode: '', doelgroepen: '', probleemschets: '' });
      navigate(`/wizard/${response.data.id}`);
    } catch (error) {
      toast.error('Kon project niet aanmaken');
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteProject = async (projectId, e) => {
    e.stopPropagation();
    if (!window.confirm('Weet u zeker dat u dit project wilt verwijderen?')) return;

    try {
      await projectsAPI.delete(projectId);
      setProjects(projects.filter(p => p.id !== projectId));
      toast.success('Project verwijderd');
    } catch (error) {
      toast.error('Kon project niet verwijderen');
    }
  };

  const filteredProjects = projects.filter(p => 
    p.titel.toLowerCase().includes(searchQuery.toLowerCase()) ||
    p.domein.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-sky-50">
      {/* Header */}
      <header className="bg-white border-b border-slate-200 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 bg-blue-900 rounded-lg flex items-center justify-center">
                <TreeDeciduous className="w-5 h-5 text-white" />
              </div>
              <div>
                <h1 className="font-bold text-slate-900">Policy Goal-Tree Wizard</h1>
                <p className="text-xs text-slate-500">{user?.organization}</p>
              </div>
            </div>
            
            <div className="flex items-center gap-4">
              <div className="text-right hidden sm:block">
                <p className="text-sm font-medium text-slate-900">{user?.name}</p>
                <p className="text-xs text-slate-500">{user?.email}</p>
              </div>
              <Button 
                variant="ghost" 
                size="icon" 
                onClick={() => navigate('/admin')}
                data-testid="admin-btn"
                title="P&C Referentiedata Beheer"
              >
                <Settings className="w-5 h-5" />
              </Button>
              <Button 
                variant="ghost" 
                size="icon" 
                onClick={handleLogout}
                data-testid="logout-btn"
              >
                <LogOut className="w-5 h-5" />
              </Button>
            </div>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Welcome Section */}
        <div className="mb-8">
          <h2 className="text-2xl font-bold text-slate-900 mb-2">
            Welkom terug, {user?.name?.split(' ')[0]}
          </h2>
          <p className="text-slate-600">
            Beheer uw doelenbomen en beleidsopgaven
          </p>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center">
                  <FolderOpen className="w-6 h-6 text-blue-900" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{projects.length}</p>
                  <p className="text-sm text-slate-500">Projecten</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 bg-emerald-100 rounded-lg flex items-center justify-center">
                  <Clock className="w-6 h-6 text-emerald-600" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">
                    {projects.filter(p => p.status === 'in_progress').length}
                  </p>
                  <p className="text-sm text-slate-500">In uitvoering</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 bg-orange-100 rounded-lg flex items-center justify-center">
                  <Building2 className="w-6 h-6 text-orange-500" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-slate-900">{user?.organization}</p>
                  <p className="text-sm text-slate-500">Organisatie</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Projects Section */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
          <div className="relative flex-1 max-w-md">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input
              placeholder="Zoeken op titel of domein..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10"
              data-testid="search-input"
            />
          </div>
          
          <Dialog open={showNewProject} onOpenChange={setShowNewProject}>
            <DialogTrigger asChild>
              <Button className="bg-blue-900 hover:bg-blue-800" data-testid="new-project-btn">
                <Plus className="w-4 h-4 mr-2" />
                Nieuw Project
              </Button>
            </DialogTrigger>
            <DialogContent className="sm:max-w-lg">
              <DialogHeader>
                <DialogTitle>Nieuw Project Aanmaken</DialogTitle>
                <DialogDescription>
                  Vul de basisgegevens in om een nieuwe doelenboom te starten
                </DialogDescription>
              </DialogHeader>
              
              <div className="space-y-4 py-4">
                <div className="space-y-2">
                  <Label htmlFor="titel">Titel beleidsopgave *</Label>
                  <Input
                    id="titel"
                    placeholder="bijv. Schuldhulpverlening 2024-2028"
                    value={newProject.titel}
                    onChange={(e) => setNewProject({...newProject, titel: e.target.value})}
                    data-testid="project-title-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="domein">Domein *</Label>
                  <Select 
                    value={newProject.domein} 
                    onValueChange={(value) => setNewProject({...newProject, domein: value})}
                  >
                    <SelectTrigger data-testid="project-domain-select">
                      <SelectValue placeholder="Selecteer domein" />
                    </SelectTrigger>
                    <SelectContent>
                      {DOMAINS.map(domain => (
                        <SelectItem key={domain} value={domain}>{domain}</SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="periode">Periode *</Label>
                  <Input
                    id="periode"
                    placeholder="bijv. 2024-2028"
                    value={newProject.periode}
                    onChange={(e) => setNewProject({...newProject, periode: e.target.value})}
                    data-testid="project-period-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="doelgroepen">Doelgroep(en) *</Label>
                  <Input
                    id="doelgroepen"
                    placeholder="bijv. Jongeren 18-27 jaar met schulden"
                    value={newProject.doelgroepen}
                    onChange={(e) => setNewProject({...newProject, doelgroepen: e.target.value})}
                    data-testid="project-target-input"
                  />
                </div>

                <div className="space-y-2">
                  <Label htmlFor="probleemschets">Probleemschets (kort) *</Label>
                  <Textarea
                    id="probleemschets"
                    placeholder="Beschrijf het probleem dat u wilt aanpakken..."
                    value={newProject.probleemschets}
                    onChange={(e) => setNewProject({...newProject, probleemschets: e.target.value})}
                    rows={3}
                    data-testid="project-problem-input"
                  />
                </div>
              </div>

              <DialogFooter>
                <Button variant="outline" onClick={() => setShowNewProject(false)}>
                  Annuleren
                </Button>
                <Button 
                  className="bg-blue-900 hover:bg-blue-800"
                  onClick={handleCreateProject}
                  disabled={creating}
                  data-testid="create-project-btn"
                >
                  {creating ? 'Aanmaken...' : 'Project Starten'}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>

        {/* Projects Grid */}
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {[1, 2, 3].map(i => (
              <Card key={i} className="h-48">
                <CardContent className="p-6">
                  <Skeleton className="h-6 w-3/4 mb-4" />
                  <Skeleton className="h-4 w-1/2 mb-2" />
                  <Skeleton className="h-4 w-full mb-4" />
                  <Skeleton className="h-8 w-20" />
                </CardContent>
              </Card>
            ))}
          </div>
        ) : filteredProjects.length === 0 ? (
          <Card className="text-center py-12">
            <CardContent>
              <FolderOpen className="w-12 h-12 text-slate-300 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-slate-900 mb-2">
                {searchQuery ? 'Geen projecten gevonden' : 'Nog geen projecten'}
              </h3>
              <p className="text-slate-500 mb-4">
                {searchQuery 
                  ? 'Probeer een andere zoekterm'
                  : 'Start uw eerste doelenboom door op "Nieuw Project" te klikken'
                }
              </p>
              {!searchQuery && (
                <Button 
                  className="bg-blue-900 hover:bg-blue-800"
                  onClick={() => setShowNewProject(true)}
                >
                  <Plus className="w-4 h-4 mr-2" />
                  Nieuw Project
                </Button>
              )}
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredProjects.map(project => (
              <Card 
                key={project.id} 
                className="project-card cursor-pointer hover:border-blue-200"
                onClick={() => navigate(`/wizard/${project.id}`)}
                data-testid={`project-card-${project.id}`}
              >
                <CardHeader className="pb-3">
                  <div className="flex items-start justify-between">
                    <div className="flex-1 min-w-0">
                      <CardTitle className="text-lg truncate">{project.titel}</CardTitle>
                      <CardDescription className="flex items-center gap-2 mt-1">
                        <Badge variant="outline" className={getDomainColor(project.domein)}>
                          {project.domein}
                        </Badge>
                        <span className="text-xs">{project.periode}</span>
                      </CardDescription>
                    </div>
                    <DropdownMenu>
                      <DropdownMenuTrigger asChild onClick={e => e.stopPropagation()}>
                        <Button variant="ghost" size="icon" className="h-8 w-8">
                          <MoreVertical className="w-4 h-4" />
                        </Button>
                      </DropdownMenuTrigger>
                      <DropdownMenuContent align="end">
                        <DropdownMenuItem 
                          className="text-red-600"
                          onClick={(e) => handleDeleteProject(project.id, e)}
                        >
                          <Trash2 className="w-4 h-4 mr-2" />
                          Verwijderen
                        </DropdownMenuItem>
                      </DropdownMenuContent>
                    </DropdownMenu>
                  </div>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-slate-600 mb-4 line-clamp-2">
                    {truncate(project.probleemschets, 100)}
                  </p>
                  <div className="flex items-center justify-between">
                    <Badge variant="outline" className={getStatusColor(project.status)}>
                      {project.status === 'concept' && 'Concept'}
                      {project.status === 'in_progress' && 'In uitvoering'}
                      {project.status === 'completed' && 'Afgerond'}
                    </Badge>
                    <div className="flex items-center gap-1 text-sm text-slate-500">
                      <Clock className="w-3 h-3" />
                      {formatDateShort(project.updated_at)}
                    </div>
                  </div>
                  <Button 
                    variant="ghost" 
                    className="w-full mt-4 text-blue-900 hover:text-blue-800 hover:bg-blue-50"
                  >
                    Doorgaan <ArrowRight className="w-4 h-4 ml-2" />
                  </Button>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
