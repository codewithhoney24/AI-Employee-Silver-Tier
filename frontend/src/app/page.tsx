'use client';

import { useState, useEffect } from 'react';
import useSWR from 'swr';
import {
  AlertCircle,
  CheckCircle,
  Clock,
  Activity,
  Mail,
  TrendingUp,
  AlertTriangle,
  RefreshCw,
  FileText,
  Zap,
  MessageCircle,
  Send,
  Brain,
  Users,
  Layers
} from 'lucide-react';

// API fetcher
const fetcher = (url: string) => fetch(url).then((res) => res.json());

// Types
interface DashboardMetrics {
  pending_count: number;
  resolved_today: number;
  emergency_count: number;
  avg_response_time: string;
  categories: {
    [key: string]: {
      pending: number;
      resolved: number;
    };
  };
  recent_activity: string[];
  last_updated: string;
  sources?: {
    gmail: number;
    whatsapp: number;
    file: number;
  };
}

interface Complaint {
  id: string;
  filename: string;
  from_email: string;
  subject: string;
  received: string;
  category: string;
  priority: string;
  status: string;
  filepath: string;
  platform?: string;
  sentiment?: string;
  urgency_score?: number;
}

// Priority badge component
function PriorityBadge({ priority }: { priority: string }) {
  const colors: { [key: string]: string } = {
    CRITICAL: 'bg-red-600 text-white shadow-lg shadow-red-500/30 border border-red-500/50',
    HIGH: 'bg-amber-500 text-black shadow-lg shadow-amber-500/30 border border-amber-500/50',
    MEDIUM: 'bg-amber-400 text-black shadow-lg shadow-amber-500/20 border border-amber-500/50',
    LOW: 'bg-green-500 text-white shadow-lg shadow-green-500/30 border border-green-500/50',
  };

  return (
    <span className={`px-3 py-1 rounded-full text-xs font-bold ${colors[priority] || 'bg-gray-500'}`}>
      {priority}
    </span>
  );
}

// Category badge component
function CategoryBadge({ category }: { category: string }) {
  const colors: { [key: string]: string } = {
    EMERGENCY: 'bg-red-500/20 text-red-400 border border-red-500/50',
    TECHNICAL: 'bg-blue-500/20 text-blue-400 border border-blue-500/50',
    BILLING: 'bg-amber-500/20 text-amber-400 border border-amber-500/50',
    GENERAL: 'bg-gray-500/20 text-gray-400 border border-gray-500/50',
  };

  return (
    <span className={`px-3 py-1 rounded text-xs font-medium border ${colors[category] || 'bg-gray-500/20'}`}>
      {category}
    </span>
  );
}

// Platform badge component
function PlatformBadge({ platform }: { platform?: string }) {
  if (!platform) return null;
  
  const icons: { [key: string]: any } = {
    gmail: Mail,
    whatsapp: MessageCircle,
    file: FileText,
  };
  
  const colors: { [key: string]: string } = {
    gmail: 'bg-red-500/20 text-red-400 border border-red-500/50',
    whatsapp: 'bg-green-500/20 text-green-400 border border-green-500/50',
    file: 'bg-blue-500/20 text-blue-400 border border-blue-500/50',
  };
  
  const Icon = icons[platform] || FileText;
  
  return (
    <span className={`px-2 py-1 rounded text-xs font-medium border flex items-center gap-1 ${colors[platform] || 'bg-gray-500/20'}`}>
      <Icon className="w-3 h-3" />
      {platform === 'gmail' ? 'Gmail' : platform === 'whatsapp' ? 'WhatsApp' : 'File'}
    </span>
  );
}

// Sentiment badge component
function SentimentBadge({ sentiment }: { sentiment?: string }) {
  if (!sentiment) return null;
  
  const colors: { [key: string]: string } = {
    angry: 'bg-red-500/20 text-red-400',
    negative: 'bg-amber-500/20 text-amber-400',
    neutral: 'bg-gray-500/20 text-gray-400',
    positive: 'bg-green-500/20 text-green-400',
  };
  
  return (
    <span className={`px-2 py-1 rounded text-xs font-medium ${colors[sentiment] || 'bg-gray-500/20'}`}>
      {sentiment.charAt(0).toUpperCase() + sentiment.slice(1)}
    </span>
  );
}

// Stat card component
function StatCard({
  title,
  value,
  icon: Icon,
  color,
  trend,
  gradient
}: {
  title: string;
  value: number | string;
  icon: any;
  color: string;
  trend?: string;
  gradient: string;
}) {
  return (
    <div className={`relative overflow-hidden rounded-2xl p-6 ${gradient} border border-white/10 shadow-xl`}>
      <div className="relative z-10">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-white/80 text-sm font-medium">{title}</p>
            <p className="text-4xl font-bold mt-2 text-white">{value}</p>
            {trend && <p className="text-xs text-white/60 mt-2">{trend}</p>}
          </div>
          <div className="p-4 rounded-2xl bg-white/10 backdrop-blur-sm">
            <Icon className="w-8 h-8 text-white" />
          </div>
        </div>
      </div>
      
      <div className="absolute -right-4 -bottom-4 w-24 h-24 bg-white/5 rounded-full blur-2xl"></div>
      <div className="absolute -left-4 -top-4 w-32 h-32 bg-white/5 rounded-full blur-2xl"></div>
    </div>
  );
}

// Complaint card component
function ComplaintCard({ complaint, onResolve }: { complaint: Complaint; onResolve: (id: string) => void }) {
  // Format date properly
  const formatDate = (dateStr: string) => {
    if (!dateStr || dateStr === 'Invalid Date') return 'Unknown';
    try {
      const date = new Date(dateStr);
      if (isNaN(date.getTime())) return dateStr;
      return date.toLocaleString();
    } catch {
      return dateStr;
    }
  };

  return (
    <div className="group relative bg-gray-900/50 backdrop-blur-sm rounded-xl border border-gray-700/50 p-4 hover:border-blue-500/50 transition-all duration-300 hover:shadow-lg hover:shadow-blue-500/10 min-w-0">
      <div className="absolute inset-0 bg-gradient-to-r from-blue-500/5 to-red-500/5 rounded-xl opacity-0 group-hover:opacity-100 transition-opacity"></div>

      <div className="relative">
        <div className="flex items-start justify-between mb-3 gap-2">
          <div className="flex-1 min-w-0">
            <h3 className="font-semibold text-white line-clamp-2 break-words">
              {complaint.subject || 'No Subject'}
            </h3>
            <p className="text-sm text-gray-400 mt-1 truncate">
              From: {complaint.from_email}
            </p>
          </div>
          <div className="flex flex-col gap-2 flex-shrink-0">
            <PriorityBadge priority={complaint.priority} />
            {complaint.platform && <PlatformBadge platform={complaint.platform} />}
          </div>
        </div>

        <div className="flex items-center gap-2 mb-3">
          <CategoryBadge category={complaint.category} />
          {complaint.sentiment && <SentimentBadge sentiment={complaint.sentiment} />}
          {complaint.urgency_score && (
            <span className="px-2 py-1 rounded text-xs font-medium bg-amber-500/20 text-amber-400 border border-amber-500/50">
              Urgency: {complaint.urgency_score}%
            </span>
          )}
        </div>

        <div className="flex items-center justify-between mt-4">
          <div className="flex items-center gap-2 text-xs text-gray-400">
            <Clock className="w-3 h-3" />
            <span className="truncate">{formatDate(complaint.received)}</span>
          </div>

          <button
            onClick={() => onResolve(complaint.id)}
            className="px-4 py-2 bg-gradient-to-r from-green-600 to-green-500 hover:from-green-500 hover:to-green-600 text-white text-sm rounded-lg transition-all duration-300 flex items-center gap-2 flex-shrink-0 shadow-lg shadow-green-500/30"
          >
            <CheckCircle className="w-4 h-4" />
            Resolve
          </button>
        </div>
      </div>
    </div>
  );
}

// Source breakdown component
function SourceBreakdown({ sources }: { sources?: { gmail: number; whatsapp: number; file: number } }) {
  if (!sources) return null;
  
  const total = sources.gmail + sources.whatsapp + sources.file;
  if (total === 0) return null;
  
  const gmailPercent = Math.round((sources.gmail / total) * 100);
  const whatsappPercent = Math.round((sources.whatsapp / total) * 100);
  const filePercent = Math.round((sources.file / total) * 100);
  
  return (
    <div className="bg-gray-900/50 backdrop-blur-sm rounded-2xl border border-gray-700/50 p-6">
      <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
        <Layers className="w-5 h-5 text-blue-400" />
        Sources
      </h2>

      <div className="flex h-4 rounded-full overflow-hidden mb-4">
        <div className="bg-red-500 transition-all" style={{ width: `${gmailPercent}%` }}></div>
        <div className="bg-green-500 transition-all" style={{ width: `${whatsappPercent}%` }}></div>
        <div className="bg-blue-500 transition-all" style={{ width: `${filePercent}%` }}></div>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <div className="text-center">
          <div className="flex items-center justify-center gap-2 mb-1">
            <Mail className="w-4 h-4 text-red-400" />
            <span className="text-2xl font-bold text-white">{sources.gmail}</span>
          </div>
          <p className="text-xs text-gray-400">Gmail</p>
        </div>
        
        <div className="text-center">
          <div className="flex items-center justify-center gap-2 mb-1">
            <MessageCircle className="w-4 h-4 text-green-400" />
            <span className="text-2xl font-bold text-white">{sources.whatsapp}</span>
          </div>
          <p className="text-xs text-gray-400">WhatsApp</p>
        </div>
        
        <div className="text-center">
          <div className="flex items-center justify-center gap-2 mb-1">
            <FileText className="w-4 h-4 text-blue-400" />
            <span className="text-2xl font-bold text-white">{sources.file}</span>
          </div>
          <p className="text-xs text-gray-400">Files</p>
        </div>
      </div>
    </div>
  );
}

// AI Features component
function AIFeatures() {
  return (
    <div className="bg-gray-900/50 backdrop-blur-sm rounded-2xl border border-gray-700/50 p-6">
      <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
        <Brain className="w-5 h-5 text-amber-400" />
        AI Features (Silver Tier)
      </h2>

      <div className="space-y-3">
        <div className="flex items-start gap-3">
          <div className="w-2 h-2 rounded-full bg-amber-400 mt-2"></div>
          <div>
            <p className="text-sm text-white font-medium">Gemini AI Classification</p>
            <p className="text-xs text-gray-400">Auto-categorize complaints with AI</p>
          </div>
        </div>

        <div className="flex items-start gap-3">
          <div className="w-2 h-2 rounded-full bg-blue-400 mt-2"></div>
          <div>
            <p className="text-sm text-white font-medium">Sentiment Analysis</p>
            <p className="text-xs text-gray-400">Detect customer emotions</p>
          </div>
        </div>

        <div className="flex items-start gap-3">
          <div className="w-2 h-2 rounded-full bg-green-400 mt-2"></div>
          <div>
            <p className="text-sm text-white font-medium">Auto Response Drafts</p>
            <p className="text-xs text-gray-400">AI-generated email responses</p>
          </div>
        </div>

        <div className="flex items-start gap-3">
          <div className="w-2 h-2 rounded-full bg-amber-400 mt-2"></div>
          <div>
            <p className="text-sm text-white font-medium">Multi-Channel Support</p>
            <p className="text-xs text-gray-400">Gmail + WhatsApp integration</p>
          </div>
        </div>
      </div>
    </div>
  );
}

// Main dashboard component
export default function Dashboard() {
  const [selectedCategory, setSelectedCategory] = useState<string>('all');
  const [selectedSource, setSelectedSource] = useState<string>('all');

  // Fetch dashboard metrics with auto-refresh
  const { data: metrics, error: metricsError, mutate } = useSWR<DashboardMetrics>(
    'http://localhost:8000/api/dashboard',
    fetcher,
    { 
      refreshInterval: 3000, // Refresh every 3 seconds
      revalidateOnFocus: true,
      revalidateOnReconnect: true,
      dedupingInterval: 1000
    }
  );

  // Fetch complaints with auto-refresh
  const { data: complaints, error: complaintsError } = useSWR<Complaint[]>(
    'http://localhost:8000/api/complaints?status=pending',
    fetcher,
    { 
      refreshInterval: 3000, // Refresh every 3 seconds
      revalidateOnFocus: true,
      revalidateOnReconnect: true,
      dedupingInterval: 1000
    }
  );

  // Handle resolve action
  const handleResolve = async (complaintId: string) => {
    try {
      const response = await fetch(`http://localhost:8000/api/complaints/${complaintId}/action`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'resolve' }),
      });

      if (response.ok) {
        mutate(); // Refresh dashboard immediately
        alert('Complaint resolved successfully!');
      } else {
        alert('Failed to resolve complaint');
      }
    } catch (error) {
      console.error('Error resolving complaint:', error);
      alert('Error resolving complaint');
    }
  };

  // Filter complaints by category and source
  const filteredComplaints = complaints?.filter(c => {
    // Category filter
    const categoryMatch = selectedCategory === 'all' || c.category.toLowerCase() === selectedCategory.toLowerCase();
    
    // Source filter - properly match platform
    const platform = (c.platform || 'file').toLowerCase();
    const sourceMatch = selectedSource === 'all' || platform === selectedSource.toLowerCase();
    
    return categoryMatch && sourceMatch;
  });

  // Calculate source breakdown from ALL complaints (not just filtered)
  const sourceBreakdown = complaints?.reduce((acc, c) => {
    const platform = (c.platform || 'file').toLowerCase();
    if (platform === 'gmail') {
      acc.gmail = (acc.gmail || 0) + 1;
    } else if (platform === 'whatsapp') {
      acc.whatsapp = (acc.whatsapp || 0) + 1;
    } else {
      acc.file = (acc.file || 0) + 1;
    }
    return acc;
  }, { gmail: 0, whatsapp: 0, file: 0 } as { gmail: number; whatsapp: number; file: number });

  return (
    <div className="min-h-screen bg-gray-950">
      {/* Animated background */}
      <div className="fixed inset-0 overflow-hidden pointer-events-none">
        <div className="absolute -top-1/2 -left-1/4 w-full h-full bg-gray-800/5 rounded-full blur-3xl animate-pulse"></div>
        <div className="absolute -bottom-1/2 -right-1/4 w-full h-full bg-gray-700/5 rounded-full blur-3xl animate-pulse" style={{ animationDelay: '1s' }}></div>
      </div>
      
      {/* Header */}
      <header className="relative bg-gray-900/80 backdrop-blur-xl border-b border-gray-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className="p-3 rounded-2xl bg-gray-800/50 backdrop-blur-sm border border-gray-700/50">
                <Zap className="w-8 h-8 text-gray-300" />
              </div>
              <div>
                <h1 className="text-2xl font-bold text-white">
                  K-Electric AI Employee
                </h1>
                <p className="text-sm text-gray-400">
                  Silver Tier • Multi-Channel Customer Support
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              <div className="flex items-center gap-2 px-4 py-2 rounded-xl bg-gray-800/50 backdrop-blur-sm border border-gray-700/50">
                <Brain className="w-4 h-4 text-gray-400" />
                <span className="text-sm text-gray-300">Gemini AI Active</span>
              </div>
              
              <button
                onClick={() => mutate()}
                className="p-3 rounded-xl bg-gray-800/50 hover:bg-gray-700/50 border border-gray-700/50 transition-all hover:scale-105"
                title="Refresh data"
              >
                <RefreshCw className="w-5 h-5 text-gray-300" />
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Main content */}
      <main className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <StatCard
            title="Pending Complaints"
            value={metrics?.pending_count || 0}
            icon={AlertCircle}
            color="#9CA3AF"
            trend="Requires attention"
            gradient="bg-gray-900/50 backdrop-blur-sm border border-gray-700/50"
          />

          <StatCard
            title="Resolved Today"
            value={metrics?.resolved_today || 0}
            icon={CheckCircle}
            color="#9CA3AF"
            trend="Good progress"
            gradient="bg-gray-900/50 backdrop-blur-sm border border-gray-700/50"
          />

          <StatCard
            title="Emergency Cases"
            value={metrics?.emergency_count || 0}
            icon={AlertTriangle}
            color="#9CA3AF"
            trend="Critical priority"
            gradient="bg-gray-900/50 backdrop-blur-sm border border-gray-700/50"
          />

          <StatCard
            title="Avg Response Time"
            value={metrics?.avg_response_time || 'N/A'}
            icon={Clock}
            color="#9CA3AF"
            gradient="bg-gray-900/50 backdrop-blur-sm border border-gray-700/50"
          />
        </div>

        {/* Enhanced features row */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
          <SourceBreakdown sources={sourceBreakdown} />
          <AIFeatures />
          
          {/* Quick filters */}
          <div className="bg-gray-900/50 backdrop-blur-sm rounded-2xl border border-gray-700/50 p-6">
            <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
              <Activity className="w-5 h-5 text-gray-400" />
              Quick Filters
            </h2>

            <div className="space-y-4">
              <div>
                <label className="text-xs text-gray-400 mb-2 block">By Category</label>
                <div className="flex flex-wrap gap-2">
                  {['all', 'EMERGENCY', 'TECHNICAL', 'BILLING', 'GENERAL'].map(cat => {
                    const isActive = selectedCategory === cat;
                    const colors: { [key: string]: string } = {
                      all: 'bg-gray-600',
                      EMERGENCY: 'bg-red-600',
                      TECHNICAL: 'bg-blue-600',
                      BILLING: 'bg-amber-600',
                      GENERAL: 'bg-gray-600',
                    };
                    
                    return (
                      <button
                        key={cat}
                        onClick={() => setSelectedCategory(cat)}
                        className={`px-3 py-1.5 text-xs rounded-lg transition-all ${
                          isActive
                            ? `${colors[cat]} text-white shadow-lg`
                            : 'bg-gray-800/50 backdrop-blur-sm border border-gray-700/50 text-gray-400 hover:bg-gray-700/50'
                        }`}
                      >
                        {cat === 'all' ? 'All' : cat}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <label className="text-xs text-gray-400 mb-2 block">By Source</label>
                <div className="flex flex-wrap gap-2">
                  {['all', 'gmail', 'whatsapp', 'file'].map(source => {
                    const isActive = selectedSource === source;
                    const icons: { [key: string]: any } = {
                      all: Activity,
                      gmail: Mail,
                      whatsapp: MessageCircle,
                      file: FileText,
                    };
                    const Icon = icons[source] || Activity;
                    
                    return (
                      <button
                        key={source}
                        onClick={() => setSelectedSource(source)}
                        className={`px-3 py-1.5 text-xs rounded-lg transition-all flex items-center gap-1 ${
                          isActive
                            ? 'bg-blue-600 text-white shadow-lg shadow-blue-500/30'
                            : 'bg-gray-800/50 backdrop-blur-sm border border-gray-700/50 text-gray-400 hover:bg-gray-700/50'
                        }`}
                      >
                        <Icon className="w-3 h-3" />
                        {source === 'all' ? 'All' : source === 'whatsapp' ? 'WhatsApp' : source.charAt(0).toUpperCase() + source.slice(1)}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Category breakdown */}
        <div className="bg-gray-900/50 backdrop-blur-sm rounded-2xl border border-gray-700/50 p-6 mb-8">
          <h2 className="text-lg font-bold text-white mb-4 flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-gray-400" />
            Complaints by Category
          </h2>

          <div className="space-y-4">
            {metrics?.categories && Object.entries(metrics.categories).map(([category, data]) => (
              <div key={category} className="flex items-center justify-between p-4 rounded-xl bg-gray-900/50 border border-gray-700/50">
                <div className="flex items-center gap-4">
                  <CategoryBadge category={category} />
                  <div className="flex-1 h-2 bg-gray-700 rounded-full overflow-hidden">
                    <div 
                      className="h-full bg-gray-600 rounded-full transition-all duration-500"
                      style={{ width: `${((data.pending + data.resolved) / Math.max((metrics.pending_count + metrics.resolved_today) || 1, 1)) * 100}%` }}
                    ></div>
                  </div>
                </div>
                <div className="text-right">
                  <p className="text-white font-semibold">{data.pending + data.resolved} total</p>
                  <p className="text-xs text-gray-400">{data.pending} pending / {data.resolved} resolved</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Pending complaints */}
        <div className="bg-gray-900/50 backdrop-blur-sm rounded-2xl border border-gray-700/50 p-6">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-lg font-bold text-white flex items-center gap-2">
              <MessageCircle className="w-5 h-5 text-gray-400" />
              Pending Complaints
            </h2>

            {selectedCategory !== 'all' || selectedSource !== 'all' ? (
              <button
                onClick={() => {
                  setSelectedCategory('all');
                  setSelectedSource('all');
                }}
                className="px-4 py-2 bg-red-500/20 backdrop-blur-sm border border-red-500/50 hover:bg-red-500/30 text-red-300 text-sm rounded-lg transition-all"
              >
                Clear Filters
              </button>
            ) : null}
          </div>

          {complaintsError ? (
            <div className="text-center py-12 text-red-400 bg-red-500/10 rounded-xl border border-red-500/30">
              <AlertCircle className="w-12 h-12 mx-auto mb-3" />
              <p>Error loading complaints. Make sure the backend is running.</p>
            </div>
          ) : !complaints || complaints.length === 0 ? (
            <div className="text-center py-12 text-gray-400 bg-gray-800/50 rounded-xl border border-gray-700/50">
              <CheckCircle className="w-12 h-12 mx-auto mb-3 text-gray-300" />
              <p className="text-lg font-semibold">No pending complaints!</p>
              <p className="text-sm text-gray-400 mt-1">All caught up. Great job!</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-2 xl:grid-cols-3 gap-4">
              {filteredComplaints?.map((complaint) => (
                <ComplaintCard
                  key={complaint.id}
                  complaint={complaint}
                  onResolve={handleResolve}
                />
              ))}
            </div>
          )}
          
          {filteredComplaints && filteredComplaints.length === 0 && complaints && complaints.length > 0 && (
            <div className="text-center py-12 text-gray-400">
              <Users className="w-12 h-12 mx-auto mb-3 opacity-50" />
              <p>No complaints match your current filters</p>
              <button
                onClick={() => {
                  setSelectedCategory('all');
                  setSelectedSource('all');
                }}
                className="mt-3 text-sm text-gray-400 hover:text-gray-300 transition-colors"
              >
                Clear all filters
              </button>
            </div>
          )}
        </div>

        {/* Footer */}
        <footer className="mt-8 text-center text-sm text-gray-500">
          <p>
            Last updated: {metrics?.last_updated ? new Date(metrics.last_updated).toLocaleString() : 'N/A'}
          </p>
          <p className="mt-2 flex items-center justify-center gap-2">
            <Zap className="w-4 h-4 text-gray-400" />
            K-Electric AI Employee v0.2 - Silver Tier | Powered by Gemini AI
          </p>
          <p className="mt-1 text-xs text-gray-600">
            Gmail + WhatsApp Integration • Auto-Response Drafts • Sentiment Analysis
          </p>
        </footer>
      </main>
    </div>
  );
}
