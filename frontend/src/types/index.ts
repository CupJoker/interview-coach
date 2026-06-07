export interface QAPair {
  id: number;
  question: string;
  answer: string;
  category: string;
  feedback?: Feedback;
}

export interface Feedback {
  qa_id?: number;
  score: number;
  strengths: string[];
  weaknesses: string[];
  reference_answer: string;
  improvement_tips: string[];
}

export interface Review {
  overall_score: number;
  summary: string;
  top_strengths: string[];
  critical_weaknesses: {
    area: string;
    severity: 'high' | 'medium' | 'low';
    evidence: string;
  }[];
  category_scores: Record<string, number | null>;
}

export interface LearningPlan {
  focus_areas: string[];
  weekly_plan: {
    week: number;
    theme: string;
    goals: string[];
    daily_tasks: {
      day: string;
      task: string;
      duration_minutes: number;
      resources: string[];
    }[];
    checkpoint: string;
  }[];
  recommended_resources: {
    title: string;
    type: string;
    url?: string;
    why: string;
  }[];
}

export interface SSEEvent {
  step: string;
  progress: number;
  transcript?: string;
  qa_pairs?: QAPair[];
  review?: Review;
  learning_plan?: LearningPlan;
  message?: string;
}

export type AppStep = 'upload' | 'analyzing' | 'results';
