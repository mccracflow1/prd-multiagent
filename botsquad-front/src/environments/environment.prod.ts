/**
 * Environment configuration for PRODUCTION
 * This file is used during production builds (ng build --prod)
 */
export const environment = {
  production: true,
  name: 'production',

  // OAuth Configuration
  oauth: {
    clientId: '9wB2b8e4MACan4I1QddrxXbpQ5MZMVy2Ut9mcE0I',
    redirectUri: 'https://plan-estrategico-fluxo-desa.telefonicawebsites.co/home',
    grantType: 'authorization_code',
    tokenEndpoint: 'https://fac2.telefonicawebsites.co/api/v1/oauth/token/',
    mfaTokenEndpoint: 'https://plan-estrategico-fluxo-desa.telefonicawebsites.co/iam/v1/security-identity/plan-estrategico/mfa-model/token',
    authorizeEndpoint: 'https://fac2.telefonicawebsites.co/api/v1/oauth/authorize'
  }
};
