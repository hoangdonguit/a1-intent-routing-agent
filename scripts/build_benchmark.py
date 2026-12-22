"""Materialize operator-authored scenarios and independent references, never LLM output.

These are draft cases until the corresponding reference/fault controls pass real tools.
Existing legacy data/dev and reference_configs are never overwritten.
"""
import copy,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'data/benchmark'
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')

def six_topology():
 nodes={f'R{i}':{'name':f'R{i}','kind':'router','interfaces':[]} for i in range(1,7)};links=[]
 for k,(a,b) in enumerate([(1,2),(2,3),(3,4),(4,5),(5,6),(6,1),(2,5)],1):
  ends=[]
  for num,last in ((a,1),(b,2)):
   n=nodes[f'R{num}'];name='eth'+str(len(n['interfaces'])+1);n['interfaces'].append({'name':name,'ipv4':f'10.6.{k}.{last}/30'});ends.append({'node':n['name'],'interface':name})
  links.append(dict(zip(('a','b'),ends)))
 for host,router in ((1,1),(2,4),(3,6)):
  r=nodes[f'R{router}'];name='eth'+str(len(r['interfaces'])+1);r['interfaces'].append({'name':name,'ipv4':f'192.168.{host}.1/24'})
  nodes[f'H{host}']={'name':f'H{host}','kind':'host','interfaces':[{'name':'eth0','ipv4':f'192.168.{host}.10/24'}],'gateway':f'192.168.{host}.1'}
  links.append({'a':{'node':r['name'],'interface':name},'b':{'node':f'H{host}','interface':'eth0'}})
 return {'topology_id':'sixrouter','nodes':list(nodes.values()),'links':links}

def traffic(path):
 def endpoint(h):return {'node':h,'interface':'eth0','ip':f'192.168.{h[1:]}.10'}
 return {'source':endpoint(path[0]),'destination':endpoint(path[-1]),'reachability':True,'required_path':path,'direction':'forward','ecmp':'all_paths'}

def references(topology,spec,reference_design):
 routers={n['name']:n for n in topology['nodes'] if n['kind']=='router'};addr={(n['name'],i['name']):i['ipv4'].split('/')[0] for n in topology['nodes'] for i in n['interfaces']}
 edges={(a['node'],b['node']):(a['interface'],addr[b['node'],b['interface']]) for l in topology['links'] for a,b in ((l['a'],l['b']),(l['b'],l['a']))}
 base={n:'hostname '+n+'\nservice integrated-vtysh-config\n!\n'+''.join('interface '+i['name']+'\n ip address '+i['ipv4']+'\n no shutdown\nexit\n!\n' for i in node['interfaces']) for n,node in routers.items()}
 result=dict(base)
 if spec['allowed_protocols']==['static']:
  for idx,c in enumerate(spec['traffic']):
   path=c['required_path'];prefix=f"192.168.{path[-1][1:]}.0/24"
   for a,b in zip(path[1:-2],path[2:-1]):
    line=f'ip route {prefix} {edges[a,b][1]}\n'
    if line not in result[a]:result[a]+=line
    if idx in spec.get('regression_indices',[]) and line not in base[a]:base[a]+=line
 elif spec['allowed_protocols']==['ospf']:
  for n in routers:
   for i in routers[n]['interfaces']:
    cost=reference_design['ospf_interface_costs'][n][i['name']]
    result[n]+=f"interface {i['name']}\n ip ospf cost {cost}\nexit\n"
   result[n]+='router ospf\n ospf router-id '+f'1.1.1.{n[1:]}'+'\n network 0.0.0.0/0 area 0.0.0.0\n'
   for l in topology['links']:
    for a,b in ((l['a'],l['b']),(l['b'],l['a'])):
     if a['node']==n and b['node'].startswith('H'):result[n]+=' passive-interface '+a['interface']+'\n'
   result[n]+='exit\n'
 else:
  announced=spec['bgp']['advertise_hosts'];denied=spec['bgp']['deny_export_hosts']
  for n in routers:
   result[n]+='ip prefix-list EXPORT seq 100 permit 0.0.0.0/0 le 32\n'
   for idx,h in enumerate(denied,1):result[n]+=f'ip prefix-list EXPORT seq {idx*5} deny 192.168.{h[1:]}.0/24\n'
   result[n]+='ip prefix-list IMPORT seq 10 permit 0.0.0.0/0 le 32\n'
   result[n]+='route-map IMPORT permit 10\n match ip address prefix-list IMPORT\nexit\nroute-map EXPORT permit 10\n match ip address prefix-list EXPORT\nexit\n'
   result[n]+='router bgp '+str(spec['bgp']['asns'][n])+f'\n bgp router-id 6.6.6.{n[1:]}\n'
   for (a,b),(iface,hop) in edges.items():
    if a==n and b in routers:result[n]+=f" neighbor {hop} remote-as {spec['bgp']['asns'][b]}\n"
   result[n]+=' address-family ipv4 unicast\n'
   for h in announced:
    if (n,h) in edges:result[n]+=f'  network 192.168.{h[1:]}.0/24\n'
   for (a,b),(iface,hop) in edges.items():
    if a==n and b in routers:result[n]+=f'  neighbor {hop} route-map EXPORT out\n  neighbor {hop} route-map IMPORT in\n'
   result[n]+=' exit-address-family\nexit\n'
 return base,result

def main():
 triangle=json.loads((ROOT/'topologies/triangle3.json').read_text());six=six_topology();save(ROOT/'topologies/sixrouter.json',six);entries=[]
 # Eight distinct source/destination/path/direction combinations per group.
 paths=[['H1','R1','R2','H2'],['H1','R1','R3','H3'],['H2','R2','R3','H3'],['H1','R1','R3','R2','H2'],['H3','R3','R1','R2','H2'],['H2','R2','R1','R3','H3'],['H3','R3','R2','R1','H1'],['H2','R2','R3','R1','H1']]
 for group in ('static','ospf','ebgp_prefix','path_regression'):
  for idx in range(8):
   split='dev' if idx<2 else 'evaluation';number=idx+1 if split=='dev' else idx-1;cid=f'{split}_{group}_{number:02d}'
   # Reuse legacy IDs and exact operator constraints for the first legacy cases.
   legacy=ROOT/f'data/dev/dev_{group}_01.input.json'
   if idx==0 and legacy.exists():
    d=json.loads(legacy.read_text());spec=json.loads((ROOT/f'data/structured/{d["case_id"]}.json').read_text());intent=d['intent'];cid=d['case_id']
   else:
    path=paths[idx];checks=[traffic(path)]
    if idx not in (2,6):checks.append(traffic(list(reversed(path))))
    spec={'schema_version':2,'case_id':cid,'allowed_protocols':['ospf' if group=='ospf' else 'bgp' if group=='ebgp_prefix' else 'static'],'traffic':checks,'protocol_requirements':[],'mutable':['routing'],'fixed':['interface_addressing','host_gateway'],'source':'operator-authored scenario table, independent of model outputs'}
    intent='Thiết lập '+('OSPF area 0' if group=='ospf' else 'route tĩnh')+'; '+ '; '.join(' → '.join(c['required_path']) for c in checks)+'. Chỉ dùng giao thức được cho phép; giữ địa chỉ interface và gateway host.'
   reference_design={}
   topo=six if group=='ebgp_prefix' else triangle
   if group=='path_regression':
    if idx==0:spec['regression_indices']=[2,3]
    else:
     # A second pair is existing traffic; avoid conflicting requirements per prefix/router.
     # Direct primary paths leave a third-router regression route independent.
     primary=[['H1','R1','R2','H2'],['H1','R1','R3','H3'],['H2','R2','R3','H3']][idx%3]
     spare=({'H1','H2','H3'}-{primary[0],primary[-1]}).pop();target=primary[-1]
     regression=[spare,'R'+spare[1:],'R'+target[1:],target]
     spec['traffic']=[traffic(primary),traffic(list(reversed(primary))),traffic(regression)]
     if idx%2:spec['traffic'].append(traffic(list(reversed(regression))))
     spec['regression_indices']=list(range(2,len(spec['traffic'])))
     # Add a transit requirement on alternating cases while keeping regression compatible.
     if idx>=3:
      spec['traffic'][0]['required_path']=[primary[0],primary[1],'R'+spare[1:],primary[-2],primary[-1]]
     intent='Thêm đường đi '+ ' → '.join(spec['traffic'][0]['required_path'])+' và chiều về được liệt kê; giữ kết nối nền '+ ' → '.join(regression)+'. Chỉ dùng static, không OSPF/BGP.'
   if group=='ospf':
    costs={n['name']:{i['name']:10 for i in n['interfaces']} for n in triangle['nodes'] if n['kind']=='router'}
    for c in spec['traffic']:
     path=c['required_path']
     if len(path)==5:
      a,b=path[1],path[-2]
      for l in triangle['links']:
       if {l['a']['node'],l['b']['node']}=={a,b}:
        for e in (l['a'],l['b']):costs[e['node']][e['interface']]=100
    reference_design['ospf_interface_costs']=costs
    spec['ospf']={'area':'0.0.0.0','passive_host_interfaces':True,'advertise_all_lans':True}
    if idx==0:spec['ospf']['uniform_link_cost']=10  # explicit operator constraint in legacy intent
    spec['protocol_requirements']=[{'protocol':'ospf','scope':'remote_lans'}]
    intent+=' Áp dụng cost công khai trong đặc tả OSPF; LAN passive, quảng bá ba LAN, không static/BGP.'
   if group=='ebgp_prefix':
    pair=[('H1','H2'),('H1','H3'),('H2','H3')][idx%3];denied=list({'H1','H2','H3'}-set(pair)) if idx%2 else []
    spec['traffic']=[traffic([pair[0],pair[1]]),traffic([pair[1],pair[0]])]
    for c in spec['traffic']:c['required_path']=[]
    if idx==2:spec['traffic']=spec['traffic'][:1]  # one-way forwarding requirement
    if idx==4:
     spec['traffic']=[]
     for a,b in (('H1','H2'),('H1','H3'),('H2','H3')):
      for pair_path in ([a,b],[b,a]):
       c=traffic(pair_path);c['required_path']=[];spec['traffic'].append(c)
    if idx==6:
     for pair_path in (['H2','H3'],['H3','H2']):
      c=traffic(pair_path);c['required_path']=[];spec['traffic'].append(c)
    if idx==7:spec['traffic']=spec['traffic'][1:]  # reverse direction only, distinct from dev
    spec['bgp']={'asns':{f'R{i}':65000+i for i in range(1,7)},'advertise_hosts':['H1','H2','H3'],'deny_export_hosts':denied,'required_remote_protocol':'bgp','peering_scope':'all_inter_as_router_links','peering_endpoints':'both_ends'}
    reference_design['prefix_checks']=[{'node':f'R{i}','prefix':f'192.168.{h[1:]}.0/24','present':h not in denied,'protocol':'bgp'} for i in range(1,7) for h in ['H1','H2','H3'] if (i,h) not in ((1,'H1'),(4,'H2'),(6,'H3'))]
    intent=f"Dùng eBGP IPv4 trên mọi link router với ASN công khai; quảng bá ba LAN. Cho {pair[0]} và {pair[1]} liên lạc hai chiều. "+('Không export prefix LAN của '+','.join(denied)+' trên bất kỳ phiên eBGP nào.' if denied else 'Cho phép quảng bá cả ba prefix LAN.')+' Không dùng OSPF/static tới LAN xa.'
   spec['case_id']=cid;spec['schema_version']=2
   # Deterministic complete Vietnamese rendering of the public problem only.
   phrases=[];regression=set(spec.get('regression_indices',[]))
   for number,c in enumerate(spec['traffic']):
    text=('Giữ kết nối nền ' if number in regression else 'Yêu cầu kết nối ')+c['source']['node']+' ('+c['source']['ip']+') tới '+c['destination']['node']+' ('+c['destination']['ip']+')'
    if c['required_path']:text+='; mọi đường chuyển tiếp khả dụng phải đi đúng chuỗi '+ ' → '.join(c['required_path'])
    phrases.append(text+'.')
   phrases.append('Chỉ dùng '+', '.join(spec['allowed_protocols'])+'; giữ nguyên địa chỉ interface và gateway host, chỉ sửa định tuyến.')
   if 'ospf' in spec:
    phrases.append('OSPF area 0.0.0.0, quảng bá tất cả LAN, interface nối host passive, các router học LAN xa bằng OSPF.')
    if 'uniform_link_cost' in spec['ospf']:phrases.append('Theo yêu cầu operator gốc, cost mọi interface bằng 10.')
   if 'bgp' in spec:
    phrases.append('Thiết lập phiên eBGP IPv4 ở cả hai đầu của mọi link router–router có ASN khác nhau trong topology, dùng ASN cố định được cung cấp riêng; quảng bá LAN H1/H2/H3.')
    phrases.append('Mọi router khác phải học các LAN được phép bằng BGP; prefix bị cấm export không được học qua BGP.')
    if spec['bgp']['deny_export_hosts']:phrases.append('Không export prefix LAN của '+','.join(spec['bgp']['deny_export_hosts'])+' qua bất kỳ phiên eBGP nào.')
   intent=' '.join(phrases)
   reg=set(spec.get('regression_indices',[]));oracle={'case_id':cid,'checks':[c for i,c in enumerate(spec['traffic']) if i not in reg],'regression_checks':[c for i,c in enumerate(spec['traffic']) if i in reg],'routing_checks':[]}
   if group=='ebgp_prefix':oracle['prefix_checks']=reference_design['prefix_checks']
   if group=='ospf':
    address={(n['name'],i['name']):i['ipv4'].split('/')[0] for n in topo['nodes'] for i in n['interfaces']}
    peers={(a['node'],b['node']):address[b['node'],b['interface']] for l in topo['links'] for a,b in ((l['a'],l['b']),(l['b'],l['a']))}
    for c in spec['traffic']:
     path=c['required_path']
     oracle['routing_checks'].append({'node':path[1],'protocol':'ospf','prefix':'192.168.'+path[-1][1:]+'.0/24','next_hop':peers[path[1],path[2]],'area':'0.0.0.0'})
    oracle['prefix_checks']=[{'node':'R'+str(i),'prefix':'192.168.'+str(j)+'.0/24','present':True,'protocol':'ospf'} for i in (1,2,3) for j in (1,2,3) if i!=j]
   base,solution=references(topo,spec,reference_design)
   directory=OUT/split/cid
   save(directory/'public.json',{'case_id':cid,'split':split,'task_group':group,'topology':str(Path('../../../..')/'topologies'/f'{topo["topology_id"]}.json'),'intent_vi':intent,'specification':spec})
   save(directory/'oracle.json',oracle)
   if reference_design:save(directory/'reference-design.json',reference_design)
   for phase,configs in (('base',base),('reference',solution)):
    for n,text in configs.items():
     p=directory/phase/f'{n}.conf';p.parent.mkdir(parents=True,exist_ok=True);p.write_text('! UNVERIFIED draft reference; independent of LLM and B0\n'+text)
   entries.append({'case_id':cid,'split':split,'task_group':group,'path':str(directory.relative_to(ROOT)),'reference_status':'UNVERIFIED'})
 save(OUT/'manifest.json',{'schema_version':2,'development_count':8,'evaluation_count':24,'prompt_tuning':'development only; no LLM requests on evaluation','entries':entries})
if __name__=='__main__':main()
