export interface ApiError {
  detail: string | { msg: string; type: string }[];
  status_code?: number;
}

export interface ApiResponse<T> {
  data: T;
  message?: string;
}
