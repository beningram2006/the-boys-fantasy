#!/usr/bin/env python3
"""Refresh 2026 ESPN statistics in the previously built The Boys Next-Gen Atlas.

This is a snapshot updater. Historical seasons 2020-2025 are preserved.
Uses ESPN's public API and overwrites index.html only after validation.
"""
from __future__ import annotations
import collections, datetime as dt, json, math, os, pathlib, re, statistics, sys, time, urllib.request

ROOT=pathlib.Path(__file__).resolve().parent
INDEX=ROOT/'index.html'
API='https://lm-api-reads.fantasy.espn.com/apis/v3/games/ffl/seasons/2026/segments/0/leagues/96353309'
VIEWS=['mTeam','mMatchupScore','mStandings','mDraftDetail','mRoster','mSettings']
YEAR=2026

def get_data():
    url=API+'?'+('&'.join('view='+s for s in VIEWS))
    headers={'User-Agent':'Mozilla/5.0 (compatible; TheBoysFantasyAtlas/1.0)', 'Accept':'application/json'}
    failure=None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url,headers=headers),timeout=45) as resp:
                raw=json.load(resp)
            if raw.get('id')!=96353309 or raw.get('seasonId')!=YEAR or not raw.get('teams') or not raw.get('schedule'):
                raise ValueError('ESPN response incomplete or mismatched league')
            return raw
        except Exception as exc:
            failure=exc
            print(f'ESPN API attempt {attempt+1} failed: {exc}',file=sys.stderr)
            if attempt<2:time.sleep(3*(attempt+1))
    raise RuntimeError(f'Could not retrieve valid ESPN data; website left unchanged: {failure}')

def main():
    raw=get_data()
    html=INDEX.read_text(encoding='utf-8')
    pat=r'(<script id="atlas-json" type="application/json">)(.*?)(</script>)'
    match=re.search(pat,html,re.S)
    if not match:raise ValueError('Embedded data script not found; refusing to alter HTML')
    d=json.loads(match.group(2))
    if len(d.get('seasons',[]))!=7:raise ValueError('Historical baseline is incomplete')
    saved_2020_2025={k:[r for r in d[k] if r.get('season')!=YEAR] for k in ('teams','games','weeks','picks','rosters','champs','seasons','settings')}
    old2026=[g for g in d['games'] if g['season']==YEAR and g['is_final']]
    reg_weeks=int(raw['settings']['scheduleSettings']['matchupPeriodCount'])
    playoff_teams=int(raw['settings']['scheduleSettings']['playoffTeamCount'])
    ids={t['id'] for t in raw['teams']}
    if len(ids)!=len(raw['teams']):raise ValueError('Duplicate team ID from ESPN')
    tby={t['id']:t for t in raw['teams']}
    o_by_team={t['id']:(t.get('owners') or [''])[0] for t in raw['teams']}
    owner_lookup={m['id']:((m.get('firstName','')+' '+m.get('lastName','')).strip() or m.get('displayName','')) for m in raw.get('members',[])}
    games=[]
    for g in raw['schedule']:
        h=g.get('home') or {};a=g.get('away') or {};hi=h.get('teamId');ai=a.get('teamId')
        if hi not in ids or ai not in ids:continue
        winner=g.get('winner','UNDECIDED')
        is_final=winner in ('HOME','AWAY','TIE')
        hs=float(h.get('totalPoints') or 0);ass=float(a.get('totalPoints') or 0)
        period=int(g['matchupPeriodId']);tier=g.get('playoffTierType') or 'NONE'
        games.append({'season':YEAR,'matchup_id':g['id'],'week':period,'home_team_id':hi,'away_team_id':ai,'home_score':hs,'away_score':ass,'winner':winner,'is_final':int(is_final),'playoff_tier':tier,'key':f'{YEAR}-{g["id"]}','homeKey':f'{YEAR}-{hi}','awayKey':f'{YEAR}-{ai}','homeName':tby[hi].get('name',f'Team {hi}'),'awayName':tby[ai].get('name',f'Team {ai}'),'homeOwner':o_by_team[hi],'awayOwner':o_by_team[ai],'margin':round(abs(hs-ass),2) if is_final else 0.,'total':round(hs+ass,2) if is_final else 0.,'type':'Regular' if period<=reg_weeks else 'Playoffs'})
    if len([g for g in games if g['is_final']])<len(old2026):raise ValueError('ESPN provided fewer final games than previous snapshot; refusing to regress')
    weekly=collections.defaultdict(dict);outcomes=collections.defaultdict(dict);opp_points=collections.defaultdict(list)
    for g in games:
        if not g['is_final'] or g['week']>reg_weeks:continue
        w=g['week'];h=g['home_team_id'];a=g['away_team_id'];weekly[w][h]=g['home_score'];weekly[w][a]=g['away_score']
        outcomes[w][h]=1. if g['winner']=='HOME' else .5 if g['winner']=='TIE' else 0.
        outcomes[w][a]=1. if g['winner']=='AWAY' else .5 if g['winner']=='TIE' else 0.
        opp_points[h].append(g['away_score']);opp_points[a].append(g['home_score'])
    weeks=[];stats=collections.defaultdict(lambda:dict(expected=0,allWins=0,allLosses=0,scores=[]))
    for week,scores in sorted(weekly.items()):
        for tid,score in scores.items():
            allwins=sum(score>other for ot,other in scores.items() if ot!=tid)
            alllosses=sum(score<other for ot,other in scores.items() if ot!=tid)
            ties=sum(score==other for ot,other in scores.items() if ot!=tid)
            denominator=max(1,len(scores)-1)
            expected=(allwins+0.5*ties)/denominator
            s=stats[tid];s['expected']+=expected;s['allWins']+=allwins;s['allLosses']+=alllosses;s['scores'].append(score)
            weeks.append({'season':YEAR,'week':week,'team_id':tid,'points':score,'all_play_wins':allwins,'all_play_losses':alllosses,'all_play_ties':ties,'expected_wins':expected,'actual_win':outcomes[week].get(tid,0),'key':f'{YEAR}-{tid}','owner':o_by_team[tid]})
    teams=[]
    for t in raw['teams']:
        tid=t['id'];r=t['record']['overall'];s=stats[tid]
        wins=float(r.get('wins',0));losses=float(r.get('losses',0));ties=float(r.get('ties',0))
        pf=float(r.get('pointsFor',0));pa=float(r.get('pointsAgainst',0))
        teams.append({'season':YEAR,'team_id':tid,'name':t.get('name',f'Team {tid}'),'abbreviation':t.get('abbrev',''),'primary_owner_id':o_by_team[tid],'wins':wins,'losses':losses,'ties':ties,'points_for':pf,'points_against':pa,'rank':t.get('rankCalculatedFinal',0) or t.get('rank',0),'final_rank':t.get('rankCalculatedFinal',0) or 0,'seed':t.get('playoffSeed'), 'owner':o_by_team[tid],'key':f'{YEAR}-{tid}','expected':round(s['expected'],3),'luck':round(wins+.5*ties-s['expected'],3),'allWins':s['allWins'],'allLosses':s['allLosses'],'avg':round(statistics.mean(s['scores']),3) if s['scores'] else 0.})
    # preserve full prior-year history and merge current snapshot
    for k,rows in saved_2020_2025.items():d[k]=rows
    d['games']+=games;d['weeks']+=weeks;d['teams']+=teams
    d['seasons'].append({'season':YEAR,'league_name':raw['settings'].get('name','The Boys 2026'),'team_count':len(teams),'regular_season_weeks':reg_weeks,'playoff_teams':playoff_teams,'current_week':raw.get('status',{}).get('currentMatchupPeriod',1)})
    d['settings'].append({'season':YEAR,'name':raw['settings'].get('name','The Boys 2026'),'size':len(teams),'regWeeks':reg_weeks,'playoffTeams':playoff_teams,'draftType':raw['settings'].get('draftSettings',{}).get('type','UNKNOWN'),'playoffReseed':raw['settings']['scheduleSettings'].get('playoffReseed',False),'isPublic':True,'scoringType':'H2H_POINTS','ppr':'PPR'})
    # Rebuild current manager's historical totals without splitting renamed teams.
    all_week_by_key=collections.defaultdict(list)
    for w in d['weeks']:all_week_by_key[w['key']].append(w)
    owned=collections.defaultdict(list)
    for t in d['teams']:owned[t['owner']].append(t)
    old_owners={o['id']:o for o in d['owners']}
    owner_games=collections.defaultdict(list)
    for g in d['games']:
        if not g['is_final']:continue
        for owner in (g['homeOwner'],g['awayOwner']):
            if owner:owner_games[owner].append(g)
    owners=[]
    for oid,ot in owned.items():
        old=old_owners.get(oid,{})
        reg_games=[g for g in owner_games[oid] if g['week']<=next((s['regular_season_weeks'] for s in d['seasons'] if s['season']==g['season']),14)]
        playoff_g=[g for g in owner_games[oid] if g not in reg_games and g['playoff_tier']=='WINNERS_BRACKET']
        playoff_w=sum((g['winner']=='HOME' and g['homeOwner']==oid) or (g['winner']=='AWAY' and g['awayOwner']==oid) for g in playoff_g)
        titles=sum(c.get('owner')==oid for c in d['champs'])
        years=sorted({t['season'] for t in ot});names=sorted({t['name'] for t in ot})
        owners.append({'id':oid,'name':old.get('name') or owner_lookup.get(oid,'Unknown manager'),'years':years,'seasons':len(ot),'wins':sum(t['wins'] for t in ot),'losses':sum(t['losses'] for t in ot),'ties':sum(t['ties'] for t in ot),'pf':round(sum(t['points_for'] for t in ot),2),'pa':round(sum(t['points_against'] for t in ot),2),'titles':titles,'playoffWins':playoff_w,'playoffGames':len(playoff_g),'games':len(reg_games),'expectedWins':round(sum(t['expected'] for t in ot),2),'allWins':sum(t['allWins'] for t in ot),'allLosses':sum(t['allLosses'] for t in ot),'teamNames':names,'bestSeason':max(ot,key=lambda t:(t['wins']-t['losses'],t['points_for']))['season'],'teamKeys':[t['key'] for t in ot],'luck':round(sum(t['luck'] for t in ot),2)})
    d['owners']=owners
    rosters=[]
    for t in raw['teams']:
        for e in (t.get('roster') or {}).get('entries',[]):
            player=e.get('playerPoolEntry',{}).get('player',{})
            if not player:continue
            rosters.append({'season':YEAR,'team_id':t['id'],'player_id':player.get('id'),'player_name':player.get('fullName') or player.get('name') or f'Player {player.get("id")}','position_id':player.get('defaultPositionId'),'lineup_slot':e.get('lineupSlotId'), 'injury_status':player.get('injuryStatus','NORMAL'),'acquisition_type':e.get('acquisitionType'),'key':f'{YEAR}-{t["id"]}'})
    d['rosters']+=rosters
    # Detect 2026 champion only after the title game exists and completed.
    finals=[g for g in games if g['is_final'] and g['playoff_tier']=='WINNERS_BRACKET']
    if finals and max(g['week'] for g in finals)>=reg_weeks+3:
        final=max(finals,key=lambda g:g['week'])
        winner_id=final['home_team_id'] if final['winner']=='HOME' else final['away_team_id']
        ct=next(t for t in teams if t['team_id']==winner_id)
        d['champs'].append({'season':YEAR,'name':ct['name'],'teamId':winner_id,'record':f'{int(ct["wins"])}-{int(ct["losses"])}','final':final,'owner':ct['owner']})
        for o in d['owners']:
            if o['id']==ct['owner']:o['titles']+=1
    # Retain original draft picks from 2026, which do not change midseason.
    d['picks']+=[p for p in json.loads(match.group(2))['picks'] if p['season']==YEAR]
    past_wins={t['team_id']:t for t in teams}
    models=[];pool=[w['points'] for w in weeks]
    league_avg=statistics.mean(pool) if pool else 110.
    league_sd=statistics.pstdev(pool) if len(pool)>1 else 25.
    for t in teams:
        s=stats[t['team_id']]['scores'];avg=statistics.mean(s) if s else league_avg
        sd=statistics.stdev(s) if len(s)>1 else league_sd
        mu=.8*avg+.2*league_avg
        mix_sd=math.sqrt(.6*sd**2+.4*league_sd**2)
        models.append({'id':t['team_id'],'name':t['name'].strip(),'wins':int(t['wins']),'losses':int(t['losses']),'ties':int(t['ties']),'pf':round(t['points_for'],2),'pa':round(t['points_against'],2),'mu':round(mu,3),'sd':round(mix_sd,3),'actualAvg':round(avg,3),'sampleSd':round(sd,3),'scores':s,'seed':t['seed']})
    future=[{'week':g['week'],'home':g['home_team_id'],'away':g['away_team_id']} for g in games if not g['is_final'] and g['week']<=reg_weeks]
    lastweek=max((g['week'] for g in games if g['is_final'] and g['week']<=reg_weeks),default=0)
    d['nextgen']={'teams':models,'future':future,'leagueAvg':round(league_avg,3),'leagueSd':round(league_sd,3),'exportWeek':lastweek,'season':YEAR,'regWeeks':reg_weeks,'playoffTeams':playoff_teams,'numSamples':len(pool),'sourceDate':dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),'sampleLimitations':'Updated ESPN snapshot. Weekly points distributions are historical and are not official ESPN projections.'}
    # Keep original HTML application and dynamically refresh its data and fixed time references.
    text=json.dumps(d,separators=(',',':'),ensure_ascii=False).replace('</','<\\/')
    out=html[:match.start(2)]+text+html[match.end(2):]
    # Generic live-data messages in the simulator; replace every previous hardcoded cutoff statement.
    out=out.replace('HISTORICAL SNAPSHOT — NOT LIVE ODDS.','MODEL ESTIMATES — ESPN SYNC ENABLED.')
    out=out.replace('The available 2026 ESPN export ends after Week 9 (saved November 15, 2026). The model treats Weeks 10–14 and playoff rounds as unknown, even though some have already occurred as of December 2026. These are conditional model estimates, not official ESPN or betting probabilities.', 'The latest ESPN public-league snapshot is embedded in this site. Refresh timing depends on scheduled GitHub Actions. These are illustrative model estimates, not official ESPN or betting probabilities.')
    out=out.replace("g.week===10 && ngState.conditional", "g.week===NG.exportWeek+1 && ngState.conditional")
    out=out.replace("if(g.week===10)nextWins[winner]++", "if(g.week===NG.exportWeek+1)nextWins[winner]++")
    out=out.replace("NG.future.filter(g=>g.week===10)","NG.future.filter(g=>g.week===NG.exportWeek+1)")
    # Replace fixed week labels in the data-lab with real current snapshot.
    out=re.sub(r'Week 10',"Week '+(NG.exportWeek+1)+'",out) if False else out
    # Important: do not corrupt JSX template strings or source by arbitrary replacements.
    outfile=INDEX.with_suffix('.html.tmp')
    outfile.write_text(out,encoding='utf-8');outfile.replace(INDEX)
    print(f'Refreshed ESPN: {len(teams)} teams, {len([g for g in games if g["is_final"]])} completed games, through regular-season week {lastweek}, {len(future)} future matchups, {len(rosters)} roster entries')

if __name__=='__main__':main()