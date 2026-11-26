const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api/v1";

type ApiErrorBody = {
  detail?: string | Array<{ msg?: string }>;
};

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type ApiRequestOptions = Omit<RequestInit, "body"> & {
  body?: unknown;
  token?: string;
};

export async function apiRequest<T>(
  path: string,
  options: ApiRequestOptions = {},
): Promise<T> {
  const { body, token, headers, ...requestOptions } = options;

  const requestHeaders = new Headers(headers);
  requestHeaders.set("Accept", "application/json");

  if (body !== undefined) {
    requestHeaders.set("Content-Type", "application/json");
  }

  if (token) {
    requestHeaders.set("Authorization", `Bearer ${token}`);
  }

  let response: Response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...requestOptions,
      headers: requestHeaders,
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store",
    });
  } catch {
    throw new ApiError(
      "Backend se connection nahi ho pa raha. Check karo ki FastAPI server running hai.",
      0,
    );
  }

  if (!response.ok) {
    let message = `Request failed (${response.status}).`;

    try {
      const errorBody = (await response.json()) as ApiErrorBody;

      if (typeof errorBody.detail === "string") {
        message = errorBody.detail;
      } else if (Array.isArray(errorBody.detail)) {
        message = errorBody.detail
          .map((item) => item.msg ?? "Invalid request")
          .join(", ");
      }
    } catch {
      // Keep the default HTTP error message.
    }

    throw new ApiError(message, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}


// ---------- Email Verification ----------

export type VerifyEmailResponse = {
  message: string;
};

export type ResendVerificationResponse = {
  message: string;
};

/**
 * Verify a user's email address using the token
 * received through the verification email.
 */
export async function verifyEmail(
  token: string,
): Promise<VerifyEmailResponse> {
  return apiRequest<VerifyEmailResponse>("/auth/verify-email", {
    method: "POST",
    body: { token },
  });
}

/**
 * Request a new email verification link.
 */
export async function resendVerificationEmail(
  email: string,
): Promise<ResendVerificationResponse> {
  return apiRequest<ResendVerificationResponse>(
    "/auth/resend-verification",
    {
      method: "POST",
      body: { email },
    },
  );
}
