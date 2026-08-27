# legacy_example.py  ← intentionally bad code for demo purposes

def proc(d, t):
    res = []
    for i in range(len(d)):
        x = d[i]
        if x != None:
            if x['s'] > t:
                if x['f'] == 1:
                    tmp = x['v'] * 1.1
                    res.append(tmp)
                else:
                    if x['f'] == 2:
                        tmp = x['v'] * 0.9
                        res.append(tmp)
                    else:
                        res.append(x['v'])
    r = 0
    for j in range(len(res)):
        r = r + res[j]
    if len(res) > 0:
        avg = r / len(res)
    else:
        avg = 0
    return avg


def chk(lst, mn, mx):
    flag = True
    for i in range(len(lst)):
        if lst[i] < mn or lst[i] > mx:
            flag = False
    return flag


def go(data, thresh, lo, hi):
    a = proc(data, thresh)
    ok = chk([a], lo, hi)
    if ok == True:
        print("ok")
        return a
    else:
        print("not ok")
        return -1
