import { UserState } from "../../../store";

/**
 * Derive authentication and IDC tool access flags from UserState for landing CTAs.
 */
const useIdcAccessState = () => {
  const storeIsAuth = UserState.useState((s) => s.isAuthenticated);
  const userId = UserState.useState((s) => s.id);
  const userActive = UserState.useState((s) => s.active);
  const rawTools = UserState.useState((s) => s.tools);

  const isAuthenticated = Boolean(storeIsAuth || (userId && userActive));
  const hasIdcAccess = Array.isArray(rawTools) && rawTools.includes("idc");

  return { isAuthenticated, hasIdcAccess };
};

export default useIdcAccessState;
