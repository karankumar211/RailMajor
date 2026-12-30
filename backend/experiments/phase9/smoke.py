import simpy,pyarrow as pa,pyarrow.parquet as pq
def run():
 env=simpy.Environment()
 resource=simpy.Resource(env,capacity=1)
 trace=[]
 def train(i):
  with resource.request() as req:
   yield req
   trace.append((i,env.now))
   yield env.timeout(3)
  trace.append((i,env.now))
 for i in range(2):env.process(train(i))
 env.run()
 assert resource.count==0 and env.now==6
 return trace
assert run()==run()==[(0,0),(0,3),(1,3),(1,6)]
buf=pa.BufferOutputStream()
table=pa.table({'time':[0,3,6]})
pq.write_table(table,buf)
assert pq.read_table(pa.BufferReader(buf.getvalue())).equals(table)
print(simpy.__version__,pa.__version__,run())
