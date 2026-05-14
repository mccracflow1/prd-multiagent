/**
 * Environment configuration for DEVELOPMENT
 * This file is used during development (ng serve)
 */
export const environment = {
  production: false,
  name: 'development',

  // Portal URL
  portalUrl: 'http://localhost:4201',

  // OAuth Configuration
  oauth: {
    clientId: '9p7xGCyn8b3nMumEZL8obccMnIsyKI4HGQMeojW4',
    redirectUri: 'http://localhost:4200/home',
    grantType: 'authorization_code',
    tokenEndpoint: 'https://fac2.telefonicawebsites.co/api/v1/oauth/token/',
    mfaTokenEndpoint: 'http://localhost:5000/mfa-model/token',
    authorizeEndpoint: 'https://fac2.telefonicawebsites.co/api/v1/oauth/authorize'
  }
};
