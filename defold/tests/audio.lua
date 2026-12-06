local run=require "game.run"
local audio=require "game.audio"

local state=run.new(1,1729,1,3)
state.enemies={}
local events={}
state.on_sound=function(_,kind,id)
    events[#events+1]={kind,id}
end
state.loot={{kind="xp",xp=1,x=state.x,y=state.y},{kind="xp",xp=2,x=state.x,y=state.y}}
run.step(state,1/60,0,0)
assert(state.xp==3 and #events==1 and events[1][1]=="xp" and events[1][2]==3,
    "crystals collected in one step must emit a single XP cue for the whole batch")

events={}
state.hazards={{kind="shock",x=state.x,y=state.y,radius=15,at=state.time,damage=1,duration=.3}}
run.step(state,1/60,0,0)
assert(#events==2 and events[1][1]=="impact" and events[2][1]=="hurt")
run.step(state,1/60,0,0)
assert(#events==2,"an active hazard must emit one impact")

state.mode,state.options="level",{9,18}
assert(not run.choose(state,2,false) and #events==2)
assert(run.choose(state,9,false) and state.artifact[1]==1 and events[3][1]=="artifact")
state.mode,state.options="level",{18}
assert(run.choose(state,18,false) and events[4][1]=="confirm")
state.loot={{kind="heal",x=state.x,y=state.y}}
run.step(state,1/60,0,0)
assert(events[5][1]=="repair")
for kind,cue in ipairs({"repair","magnet","chill"}) do
    state.crates={{kind=kind,x=state.x,y=state.y,expires=state.time+10}}
    run.step(state,1/60,0,0)
    assert(#state.crates==0 and events[#events][1]==cue)
end

local plays,gains,stops,groups={},{},{},{}
sound={
    play=function(url,options) plays[#plays+1]={url,options} end,
    set_gain=function(url,gain) gains[url]=gain end,
    stop=function(url) stops[url]=true end,
    set_group_gain=function(group,gain) groups[group]=gain end,
}
local mix=audio.new()
audio.update(mix,.4,"launch_wait",1,0)
assert(plays[1][1]=="/audio#night" and gains["/audio#night"]>0)
audio.update(mix,.1,"launch_movie",1,.7)
assert(plays[2][1]=="/audio#factory" and gains["/audio#night"]>0)
audio.update(mix,.4,"launch_movie",1,1.1)
assert(stops["/audio#night"])
audio.battle(mix,state,"weapon",5)
audio.battle(mix,state,"weapon",5)
assert(#plays==3 and plays[3][1]=="/audio#disk")
audio.battle(mix,state,"boss_warn",nil,state.x+300,state.y)
assert(#plays==3)
audio.battle(mix,state,"boss_warn",nil,state.x+60,state.y)
assert(plays[4][1]=="/audio#area_warn" and plays[4][2].pan>0)
mix.focused=false
audio.update(mix,1,"launch_movie",1,1.1)
assert(stops["/audio#factory"])
assert(groups.master==1 and groups.effects==1 and groups.ambience==1)
local saved={master=70,effects=50,ambience=0,muted=true}
local restored=audio.new(saved)
audio.update(restored,.1,"launch_wait",1,0)
assert(groups.master==0 and groups.effects==.25 and groups.ambience==0)
audio.play(restored,"ui")
assert(#plays==5,"muted sound effects must not enqueue playback")
restored.settings.muted=false
audio.apply_settings(restored)
assert(math.abs(groups.master-.49)<1e-9 and saved.muted)
local malformed=audio.new({master=-1,effects=999,ambience="bad"})
assert(malformed.settings.master==0 and malformed.settings.effects==100 and malformed.settings.ambience==100)

plays={}
local pickup_mix=audio.new()
audio.update(pickup_mix,.2,"run",state.arena)
local arena_url=plays[1][1]
audio.battle(pickup_mix,state,"xp",1)
audio.battle(pickup_mix,state,"xp",9)
assert(#plays==2 and plays[2][1]=="/audio#xp")
audio.update(pickup_mix,.15,"run",state.arena)
audio.battle(pickup_mix,state,"xp",9)
assert(plays[3][1]=="/audio#xp" and plays[3][2].gain>plays[2][2].gain)
local arena_gain=gains[arena_url]
audio.update(pickup_mix,.3,"pause",state.arena)
assert(#plays==3 and gains[arena_url]<arena_gain and gains[arena_url]>0)
audio.update(pickup_mix,.5,"run",state.arena)
assert(#plays==3 and gains[arena_url]>arena_gain,"resuming must keep the same loop")

plays={}
local interface=audio.new()
audio.play(interface,"hero_select")
audio.play(interface,"arena_select")
audio.play(interface,"level")
assert(#plays==2 and plays[1][1]=="/audio#hero_select" and plays[2][1]=="/audio#level",
    "rapid selectors share a cooldown without suppressing a modal")
audio.update(interface,.08,"ended",state.arena)
audio.play(interface,"arena_select")
assert(plays[3][1]=="/audio#arena_select" and math.abs(plays[3][2].speed-1)<.03)
assert(plays[1][2].speed~=plays[3][2].speed and not interface.duck_until)
interface.settings.muted=true
audio.play(interface,"chest_open")
assert(#plays==3)

print("Audio: loot, hazards, rate limits, interface and modals, ambience crossfade and pause, spatial warning, saved levels and mute passed")
