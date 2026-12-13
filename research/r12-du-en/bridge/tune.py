from pathlib import Path
p=Path('bridge.py')
s=p.read_text()
s=s.replace("    slopes=[]\n", "    slopes=[]; civil=[]\n")
s=s.replace("        levels=t.region(p)\n", """        # A thin visualization envelope, not a claimed fill/stone thickness.
        civil.append(part('virtual-bank-'+end,'terrain_hypothesis',p,lambda x,s:H(x,s)-.02,H))
        levels=t.region(p)
""")
s=s.replace("            nativeR11=None,banks=slopes,beds=beds,trialWoodClearanceM=trial,appliedTimberLiftM=lift))", "            nativeR11=None,banks=slopes,beds=beds,civilParts=civil,trialWoodClearanceM=trial,appliedTimberLiftM=lift))")
s=s.replace("namedApproachGradePct=r11['metrics']['rampGradePct'],banks=[],beds=[])", """namedApproachGradePct=r11['metrics']['rampGradePct'],banks=[],beds=[],civilParts=[],
               r11CentreProxyBySeat={w['part']:w['seatTopGapM'] for w in r11['footprintWitnesses'] if w['type']=='pad-and-seat'})""")
s=s.replace("            max_intr=max(0,-min(top_to_wood)) if top_to_wood else 0", "            crown_intr=max(0,-min(top_to_wood)) if top_to_wood else 0")
s=s.replace("                max_intr=max(max_intr,max(0,-min(pt)) if pt else 0)", "                post_intr=max(0,-min(pt)) if pt else 0")
s=s.replace("                pt=[];lower_contact=upper_contact=0", "                pt=[];lower_contact=upper_contact=post_intr=0")
s=s.replace("                              maxSeatOrPostInterferenceM=max_intr,", """                              r11CentreGapProxyM=cand.get('r11CentreProxyBySeat',{}).get(st['name']),
                              maxSeatCrownInterferenceM=crown_intr,maxPostCapInterferenceM=post_intr,
                              maxSeatOrPostInterferenceM=max(crown_intr,post_intr),""")
s=s.replace("        maxintr=max(r['maxSeatOrPostInterferenceM'] for r in seats)", """        maxintr=max(r['maxSeatOrPostInterferenceM'] for r in seats)
        maxcrown=max(r['maxSeatCrownInterferenceM'] for r in seats)
        maxpost=max(r['maxPostCapInterferenceM'] for r in seats)
        td=params['studyThresholds']
        signs=[v for s in native for v in (s['signedDeltaMinM'],s['signedDeltaMaxM']) if v is not None]
        if cand['id'] in ('BR-B','BR-C'):
            h0=-td['stepM']-min(signs);h1=td['stepM']-max(signs);h2=td['timberM']-minsuper
            cand['uniformVerticalSensitivity']={'endpointAllowedLiftM':[h0,h1],'woodRequiredLiftM':h2,
                                                'overlaps':max(h0,h2)<=h1,
                                                'scope':'native endpoints, fixed XY/profile, timber superstructure only, excludes bearing/member changes'}
        else: cand['uniformVerticalSensitivity']=None""")
s=s.replace("                    directBearingM2=direct,structural='UNKNOWN'", """                    maxCrownInterferenceM=maxcrown,maxPostCapInterferenceM=maxpost,
                    crownInterferenceCount=sum(r['maxSeatCrownInterferenceM']>EPS for r in seats),
                    postCapInterferenceCount=sum(r['maxPostCapInterferenceM']>EPS for r in seats),
                    r11CentreProxyInterferenceCount=sum(r['r11CentreGapProxyM'] is not None and r['r11CentreGapProxyM']<-EPS for r in seats) if cand['id']!='BR-D' else None,
                    nativeEndpointStudy='PASS' if max(Y)<=td['stepM'] else 'FAIL',
                    commonEndpointStudy='PARTIAL' if len(X)<2 else ('PASS' if max(X)<=td['stepM'] else 'FAIL'),
                    woodClearanceStudy='PASS' if minsuper>=td['timberM'] else 'FAIL',
                    crownAndCapStudy='PASS' if maxintr<=EPS else 'FAIL',
                    approachGradeStudy='PASS' if max(map(abs,cand['namedApproachGradePct']))<=td['gradePct'] else 'FAIL',
                    directBearingM2=direct,structural='UNKNOWN'""")
s=s.replace("    mats=[dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=f,metallicFactor=0,roughnessFactor=.85),doubleSided=True)", "    mats=[dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=f,metallicFactor=0,roughnessFactor=.85),doubleSided=True)")
s=s.replace("material=0 if p['material']=='wood' else 1", "material={'wood':0,'stone':1,'terrain_hypothesis':2}[p['material']]")
s=s.replace("('stone',[.43,.48,.46,1])]", "('stone',[.43,.48,.46,1]),('terrain hypothesis',[.23,.51,.28,1])]")
s=s.replace("    return D\n", """    surface=dict(id='BR-D-BANK-LAYER',parts=d['civilParts'])
    (A.out/'BR-D-BANK-LAYER.obj').write_text(obj(surface))
    (A.out/'BR-D-BANK-LAYER.glb').write_bytes(glb(surface))
    return D
""")
p.write_text(s)

