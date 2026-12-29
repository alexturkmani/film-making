"""Cut list and dialogue. Shot ids keep the story order; 7.5 and 8.5 are the shouting close-ups."""
SHOTS = [(1,3.1),(2,2.3),(3,1.7),(4,2.0),(5,2.6),(6,1.0),(7,1.6),(7.5,1.6),(8,2.4),(8.5,1.4),(9,2.4),(10,2.7),(11,2.2),(12,1.4),(13,1.9),(14,1.7),(15,3.3)]
START = {}; _t = 0.
for _i, _d in SHOTS: START[_i] = round(_t, 4); _t += _d
TOTAL = round(_t, 4)
# id: (speaker, shot, offset, Japanese, English, speed, semitones, expression, tail stretch, drive)
LINES = {
 'l1': ('c',1,1.0,'逃げなかったか、愚か者め！','You didn’t run, you fool!',1.08,1.0,1.2,1.0,1.1),
 'l2': ('o',2,.14,'てめえをぶっ倒すまで、帰れねえんだよ！','I’m not leaving till I’ve beaten you flat!',1.14,4.0,1.35,1.0,1.6),
 'l3': ('c',3,.40,'跪け！','KNEEL!',.92,2.0,1.35,1.0,1.4),
 'l4': ('o',4,.02,'うおおおおっ！','RAAAAAH!',.9,5.0,1.3,2.2,2.0),
 'l5': ('c',7.5,.08,'どうした！その程度か！','What’s wrong?! Is that all you’ve got?!',1.05,3.0,1.35,1.0,1.5),
 'l6': ('c',8,.20,'消え失せろ！','DISAPPEAR!',.90,3.5,1.35,1.0,1.6),
 'l8': ('o',8.5,.08,'まだまだだ！','NOT EVEN CLOSE!',.95,5.0,1.35,1.0,1.8),
 'l9': ('o',9,.10,'吹っ飛べ！','GET LOST!',.85,5.0,1.3,1.12,1.8),
 'l10':('c',10,.48,'終わりだ！滅びろ！','It’s over! PERISH!',.90,4.0,1.35,1.0,1.7),
 'l11':('o',11,.70,'ここからが沸点だ！','This… is my BOILING POINT!',1.0,3.0,1.3,1.0,1.5),
 'l13':('o',13,.04,'必殺！全開汽笛！','Finishing move! FULL WHISTLE!',1.0,5.0,1.3,1.0,1.8),
 'l15':('o',15,1.05,'ふん、いい湯加減だ。','Hmph. Perfect temperature.',.90,.5,1.0,1.0,1.0)}
