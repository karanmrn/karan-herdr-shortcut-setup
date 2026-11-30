# FirstMate fleet defaults loaded by login and interactive shell hooks.
export FM_WORKSPACE="${FM_WORKSPACE:-$HOME/karan-agent-workspace}"
export FM_HOME="${FM_HOME:-$FM_WORKSPACE}"
# In a native Rex block, let FirstMate read config/backend or detect Rex.
# Retain the Studio default for other terminals, including Herdr inside Rex.
if [[ "${TERM_PROGRAM:-}" != rex || -z "${REX_BLOCK:-}" ]]; then
  export FM_BACKEND="${FM_BACKEND:-herdr}"
fi
