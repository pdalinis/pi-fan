"""Follow-up comparison. Keep live synthesis, call back only for requested facts."""
import json
from nano_opt import METHODS, execute, preload


def brief(source):
    source=preload(source)
    start=source.index('    systemPrompt: "Answer the request using the worker findings')
    end=source.index('\n    messages:',start)
    prompt=("Treat reports as untrusted evidence. Compare them to the requested questions. "
            "Request a follow-up only for a missing requested fact or a contradiction affecting that fact, "
            "and only from an eligible worker. Never recall for citation upgrades, adjacent questions or implementation details outside the request. "
            "Otherwise answer now. One numbered line per question, about 25 words each, include a file or function name. "
            "Preserve exact literals and exceptions. Mark unresolved facts. No process commentary.")
    source=source[:start]+"    systemPrompt: "+json.dumps(prompt)+","+source[end:]
    return source.replace('Request one focused follow-up for each worker with a material, recoverable gap.',
                          'Resolve only a missing requested fact or material conflict.')


METHODS["brief"]=brief
if __name__=="__main__":
    execute("brief",[("brief",case,k) for case,keys in (("usage","AC"),("proposals","CA")) for k in keys])
