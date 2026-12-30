from hashlib import sha256
import io
import torch
from sb3_contrib.common.maskable.policies import MaskableActorCriticPolicy
from .environment import RailEnv

def load_policy(blob,checksum):
    if sha256(blob).hexdigest()!=checksum:
        raise ValueError("checkpoint integrity")
    env=RailEnv(None)
    model=MaskableActorCriticPolicy(env.observation_space,env.action_space,lambda _:0.,net_arch=[64,64])
    model.load_state_dict(torch.load(io.BytesIO(blob),map_location="cpu",weights_only=True)["policy"])
    model.eval()
    @torch.inference_mode()
    def predict(obs,mask):
        action,_=model.predict(obs,action_masks=mask,deterministic=True)
        return int(action.item())
    return predict
