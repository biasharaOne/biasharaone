# Frontend Requirement: Dedicated "Password Set" Workflow

## Overview
To provide a premium onboarding experience for new organization owners, we are separating the **Account Initialization** (Set Password) from the standard **Password Reset** flow. This allows for specific "Welcome" messaging and a more intuitive first-time setup.

## 1. New Route Pattern
The frontend should implement a new route:
`/[locale]/auth/password/set/confirm/{uid}/{token}`

## 2. UI/UX Requirements
*   **Page Title**: "Welcome to Biashara One!" or "Complete Your Registration".
*   **Context**: Display a message like: *"An account has been created for your organization. Please set a secure password to activate your dashboard."*
*   **Fields**:
    *   `new_password1` (Password)
    *   `new_password2` (Confirm Password)
*   **Action**: A "Set Password & Login" button.

## 3. API Integration
The page should use the same backend confirmation endpoint as the reset flow to ensure security, but the frontend should handle the "Success" state differently (redirecting to an onboarding wizard instead of just the login page).

*   **Endpoint**: `POST /api/v1/users/auth/password/reset/confirm/`
*   **Payload**:
```json
{
  "uid": "{uid_from_url}",
  "token": "{token_from_url}",
  "new_password1": "...",
  "new_password2": "..."
}
```

## 4. Success Behavior
Upon successful `200 OK`:
1.  Optionally log the user in automatically (using the returned tokens if applicable).
2.  Redirect the user to the **Dashboard Welcome Page** or **Setup Wizard**.

## 5. Security Note
*   The `uid` provided in the URL is the **Hexadecimal version** of the User's UUID.
*   The `token` is a one-time-use secure token. Once submitted, it will expire.
