// Override of richie-education `js/api/authentication.ts` (see overrides.json), so
// that the login and register of the user menu use the `next_url` of the LMS
// backend. Remove it when Richie includes
// https://github.com/openfun/richie/pull/2882.
/**
 * Authentication API
 *
 * Select the right authentication API according to authentication backend
 * provided in __richie_frontend_context
 *
 */
import { handle } from 'utils/errors/handle';
import { AuthenticationBackend } from 'types/commonDataProps';
import { Nullable } from 'types/utils';
import context from 'utils/context';
import { APIAuthentication, APIBackend } from 'types/api';
import DummyApiInterface from 'api/lms/dummy';
import KeycloakApiInterface from 'api/auth/keycloak';
import OpenEdxDogwoodApiInterface from 'api/lms/openedx-dogwood';
import OpenEdxHawthornApiInterface from 'api/lms/openedx-hawthorn';
import OpenEdxFonzieApiInterface from 'api/lms/openedx-fonzie';
import OpenEdxFonzieKeycloakApiInterface from 'api/lms/openedx-fonzie-keycloak';
import { LMS_BACKENDS } from 'api/configuration';

const AuthenticationAPIHandler = (): Nullable<APIAuthentication> => {
  const AUTHENTICATION: AuthenticationBackend = context?.authentication;
  if (!AUTHENTICATION) return null;

  // The `next_url` is configured on the LMS backend, use the one of the LMS
  // the authentication is delegated to.
  const nextURL = LMS_BACKENDS.find((lms) => lms.endpoint === AUTHENTICATION.endpoint)?.next_url;

  switch (AUTHENTICATION.backend) {
    case APIBackend.DUMMY:
      return DummyApiInterface(AUTHENTICATION).user;
    case APIBackend.KEYCLOAK:
      return KeycloakApiInterface(AUTHENTICATION).user;
    case APIBackend.OPENEDX_DOGWOOD:
      return OpenEdxDogwoodApiInterface(AUTHENTICATION).user;
    case APIBackend.OPENEDX_HAWTHORN:
      return OpenEdxHawthornApiInterface(AUTHENTICATION, { routes: {}, nextURL }).user;
    case APIBackend.FONZIE:
      return OpenEdxFonzieApiInterface(AUTHENTICATION).user;
    case APIBackend.FONZIE_KEYCLOAK:
      return OpenEdxFonzieKeycloakApiInterface(AUTHENTICATION).user;
    default:
      handle(new Error(`No Authentication Backend found for ${AUTHENTICATION.backend}.`));
      return null;
  }
};

export const AuthenticationApi = AuthenticationAPIHandler();
