# every person of San Andreas (work/ped/all.json) by pedbody.py, six at a time; what failed is listed at the end
export PYTHONPATH=D:/VC2VI/pylib; cd /d/SADLC/tools; W=/d/SADLC/work/ped; mkdir -p $W/logs
python -c "
import json
print(*[q[0] for q in json.load(open('D:/SADLC/work/ped/all.json')) if q[0]!='null' and not q[0].startswith('special')]+'cj tenpen pulaski hern'.split(),sep='\n')" | tr -d '\r' | sort -u > $W/names.txt
xargs -P 6 -I{} sh -c "python pedbody.py {} > $W/logs/{}.log 2>&1" < $W/names.txt
n=0; for k in $(cat $W/names.txt); do if grep -q "BUILT $k" $W/logs/$k.log; then n=$((n+1)); else echo "FAILED $k: $(tail -1 $W/logs/$k.log | cut -c1-160)"; fi; done; echo "$n built of $(wc -l < $W/names.txt)"
