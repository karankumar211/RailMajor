import ortools
from ortools.sat.python import cp_model as cp


def smoke():
    model=cp.CpModel()
    start=model.new_int_var(0,20,"start")
    chosen=model.new_bool_var("chosen")
    model.add(chosen==1)
    uses=[model.new_fixed_size_interval_var(0,4,"fixed"),
          model.new_optional_fixed_size_interval_var(start,3,chosen,"optional")]
    model.add_no_overlap(uses)
    model.add_cumulative(uses,[1,1],1)
    model.minimize(start)
    model.add_hint(start,4)
    solver=cp.CpSolver()
    solver.parameters.num_search_workers=1
    solver.parameters.max_time_in_seconds=2
    status=solver.solve(model)
    assert status==cp.OPTIMAL and solver.value(start)==4
    print(ortools.__version__,solver.status_name(status),solver.objective_value)


if __name__=="__main__":
    smoke()
