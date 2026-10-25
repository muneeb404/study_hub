export type Role = "admin" | "instructor" | "student";

export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  role: Role;
  date_joined: string;
}

export interface Course {
  id: number;
  instructor: string;
  title: string;
  description: string;
  category: string;
  is_available: boolean;
  created_at: string;
}

export interface Enrollment {
  id: number;
  student: string;
  course: number;
  course_title: string;
  enrolled_at: string;
}

export interface Lesson {
  id: number;
  course: number;
  course_title: string;
  title: string;
  description: string;
  created_at: string;
}

export interface Assignment {
  id: number;
  lesson: number;
  course: number;
  title: string;
  description: string;
  instructions: string;
  deadline: string;
  created_at: string;
}

export interface Submission {
  id: number;
  student: string;
  assignment: number;
  assignment_title: string;
  submitted_text: string;
  submitted_at: string;
  grade: string | number | null;
  feedback: string;
}

export interface Dashboard {
  role: Role;
  enrollments?: Enrollment[];
  submissions?: Submission[];
  courses?: Course[];
  enrollment_count?: number;
  submission_count?: number;
  user_count?: number;
  course_count?: number;
}
