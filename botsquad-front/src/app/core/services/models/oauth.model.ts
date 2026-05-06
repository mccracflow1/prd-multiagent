export interface MfaTokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  refresh_token?: string;
  scope?: string;
  id_token?: string;
  message?: string;
  status?: string;
}

export interface AppTokenResponse {
  error: number;
  message: string;
  values: {
    username: string;
    group: string[];
    first_name: string;
    last_name: string;
    access_token?: string;
  };
  code: number;
}

export interface UserInfo {
  username: string;
  firstName: string;
  lastName: string;
  groups: string[];
}

export function findComprasGroup(groups: string[]): string | null {
  return groups.find(group =>
    group.toLowerCase().startsWith('compras_')
  ) || null;
}
