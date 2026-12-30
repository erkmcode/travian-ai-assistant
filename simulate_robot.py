"""Sentetik uzun dönem raporunu standart çıktıya yaz."""
import json
from travian.simulator import Simulator, sample_economy, Permissions
from travian.robot import Controller,Mode,State


def simulate(hours):
    g=Simulator(sample_economy())
    start=g.village()
    r=Controller(g,Mode.AUTONOMOUS_SIMULATION,Permissions(runtime=hours*3600))
    result=r.run()
    end=g.village()
    return dict(hours=hours,seconds=g.time,status=result.name,replans=r.revision,
                builds=len(r.completed),gold=g.state.gold,days=g.daily,
                start=start.stock,end=end.stock,delta=[x-y for x,y in zip(end.stock,start.stock)],
                spent=g.state.spent,start_net=start.rates,end_net=end.rates,
                errors=[e[4] for e in r.events if e[3]==State.ERROR.name],
                history=[dict(slot=a.position,building=a.kind,level=a.target,start=a.start,
                              finish=a.finish,cost=a.cost,gold=a.gold) for a in r.completed])


if __name__=="__main__":
    print(json.dumps([simulate(h) for h in (6,24,72,168)],ensure_ascii=False,indent=2))
