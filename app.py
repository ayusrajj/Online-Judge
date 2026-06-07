import os, json, uuid, hashlib, tempfile, shutil, subprocess
from datetime import datetime, timedelta
from functools import wraps
from flask import (Flask, render_template, request, redirect, url_for,
                   session, flash, jsonify, g, abort)
import mysql.connector
from config import Config

app = Flask(__name__)
app.secret_key = Config.SECRET_KEY

def get_db():
    if 'db' not in g:
        g.db = mysql.connector.connect(
            host=Config.MYSQL_HOST, user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD, database=Config.MYSQL_DATABASE,
            autocommit=True)
    return g.db

@app.teardown_appcontext
def close_db(exc):
    db = g.pop('db', None)
    if db: db.close()

def query_db(sql, params=None, one=False, commit=False):
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute(sql, params or ())
    if commit:
        db.commit()
        lid = cur.lastrowid
        cur.close()
        return lid
    res = cur.fetchone() if one else cur.fetchall()
    cur.close()
    return res

def hash_password(pw):
    return hashlib.sha256(pw.encode()).hexdigest()

def get_current_user():
    tok = session.get('session_token')
    if not tok: return None
    return query_db(
        "SELECT u.* FROM users u JOIN sessions s ON u.user_id=s.user_id "
        "WHERE s.session_id=%s AND s.expires_at>NOW()", (tok,), one=True)

def login_required(f):
    @wraps(f)
    def dec(*a, **kw):
        u = get_current_user()
        if not u:
            flash('Please log in.', 'warning')
            return redirect(url_for('login'))
        g.user = u
        return f(*a, **kw)
    return dec

def admin_required(f):
    @wraps(f)
    def dec(*a, **kw):
        u = get_current_user()
        if not u or u['role'] != 'admin': abort(403)
        g.user = u
        return f(*a, **kw)
    return dec

@app.context_processor
def inject_user():
    return {'current_user': get_current_user()}

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        un = request.form.get('username','').strip()
        em = request.form.get('email','').strip()
        pw = request.form.get('password','')
        if not un or not em or not pw:
            flash('All fields required.','danger')
            return render_template('register.html')
        if len(pw) < 6:
            flash('Password must be 6+ chars.','danger')
            return render_template('register.html')
        if query_db("SELECT user_id FROM users WHERE username=%s OR email=%s",(un,em),one=True):
            flash('Username/email taken.','danger')
            return render_template('register.html')
        query_db("INSERT INTO users (username,email,password_hash) VALUES (%s,%s,%s)",
                 (un,em,hash_password(pw)), commit=True)
        flash('Account created! Login now.','success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        em = request.form.get('email','').strip()
        pw = request.form.get('password','')
        u = query_db("SELECT * FROM users WHERE email=%s AND password_hash=%s",
                     (em, hash_password(pw)), one=True)
        if not u:
            flash('Invalid credentials.','danger')
            return render_template('login.html')
        tok = uuid.uuid4().hex
        exp = datetime.now() + timedelta(days=7)
        query_db("INSERT INTO sessions (session_id,user_id,expires_at) VALUES (%s,%s,%s)",
                 (tok, u['user_id'], exp), commit=True)
        session['session_token'] = tok
        flash(f'Welcome, {u["username"]}!','success')
        return redirect(url_for('problems'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    tok = session.pop('session_token', None)
    if tok: query_db("DELETE FROM sessions WHERE session_id=%s",(tok,),commit=True)
    flash('Logged out.','info')
    return redirect(url_for('index'))

@app.route('/')
def index():
    pc = query_db("SELECT COUNT(*) as c FROM problems WHERE is_public=TRUE",one=True)['c']
    uc = query_db("SELECT COUNT(*) as c FROM users",one=True)['c']
    sc = query_db("SELECT COUNT(*) as c FROM submissions",one=True)['c']
    return render_template('index.html', problem_count=pc, user_count=uc, submission_count=sc)

@app.route('/problems')
def problems():
    diff = request.args.get('difficulty','')
    tag = request.args.get('tag','')
    sql = """SELECT p.problem_id,p.title,p.difficulty,p.time_limit_ms,
             COUNT(DISTINCT CASE WHEN s.verdict='AC' THEN s.user_id END) as solve_count,
             COUNT(s.sub_id) as total_submissions
             FROM problems p LEFT JOIN submissions s ON p.problem_id=s.problem_id
             WHERE p.is_public=TRUE"""
    params = []
    if diff: sql += " AND p.difficulty=%s"; params.append(diff)
    if tag:  sql += " AND p.problem_id IN (SELECT problem_id FROM problem_tags pt JOIN tags t ON pt.tag_id=t.tag_id WHERE t.name=%s)"; params.append(tag)
    sql += " GROUP BY p.problem_id ORDER BY p.problem_id"
    plist = query_db(sql, params)
    for p in plist:
        if p['total_submissions'] > 0:
            ac = query_db("SELECT COUNT(*) as c FROM submissions WHERE problem_id=%s AND verdict='AC'",(p['problem_id'],),one=True)['c']
            p['acceptance'] = round(ac/p['total_submissions']*100, 1)
        else: p['acceptance'] = 0.0
    user = get_current_user()
    solved_set, attempted_set = set(), set()
    if user:
        solved_set = {r['problem_id'] for r in query_db("SELECT DISTINCT problem_id FROM submissions WHERE user_id=%s AND verdict='AC'",(user['user_id'],))}
        attempted_set = {r['problem_id'] for r in query_db("SELECT DISTINCT problem_id FROM submissions WHERE user_id=%s",(user['user_id'],))}
    tags = query_db("SELECT * FROM tags ORDER BY name")
    return render_template('problems.html', problems=plist, tags=tags,
                           solved_set=solved_set, attempted_set=attempted_set,
                           filter_difficulty=diff, filter_tag=tag)

@app.route('/problems/<int:pid>')
def problem_detail(pid):
    p = query_db("SELECT * FROM problems WHERE problem_id=%s",(pid,),one=True)
    if not p: abort(404)
    samples = query_db("SELECT * FROM test_cases WHERE problem_id=%s AND is_sample=TRUE ORDER BY tc_id",(pid,))
    tags = query_db("SELECT t.* FROM tags t JOIN problem_tags pt ON t.tag_id=pt.tag_id WHERE pt.problem_id=%s",(pid,))
    return render_template('problem_detail.html', problem=p, samples=samples, tags=tags)

@app.route('/leaderboard')
def leaderboard():
    users = query_db("""SELECT u.user_id,u.username,u.problems_solved,u.coins,
        COUNT(s.sub_id) as total_submissions,
        COUNT(CASE WHEN s.verdict='AC' THEN 1 END) as accepted_count
        FROM users u LEFT JOIN submissions s ON u.user_id=s.user_id
        WHERE u.role='user' GROUP BY u.user_id
        ORDER BY u.problems_solved DESC, total_submissions ASC LIMIT 100""")
    for i, u in enumerate(users):
        u['rank'] = i + 1
        u['accuracy'] = round(u['accepted_count']/u['total_submissions']*100,1) if u['total_submissions']>0 else 0.0
    return render_template('leaderboard.html', users=users)

@app.route('/submissions')
@login_required
def my_submissions():
    subs = query_db("""SELECT s.*,p.title as problem_title FROM submissions s
        JOIN problems p ON s.problem_id=p.problem_id WHERE s.user_id=%s
        ORDER BY s.submitted_at DESC LIMIT 100""",(g.user['user_id'],))
    return render_template('submissions.html', submissions=subs)

@app.route('/submissions/<int:sid>')
@login_required
def submission_detail(sid):
    sub = query_db("SELECT s.*,p.title as problem_title FROM submissions s JOIN problems p ON s.problem_id=p.problem_id WHERE s.sub_id=%s",(sid,),one=True)
    if not sub: abort(404)
    if sub['user_id']!=g.user['user_id'] and g.user['role']!='admin': abort(403)
    return render_template('submission_detail.html', sub=sub)

@app.route('/admin')
@admin_required
def admin_panel():
    probs = query_db("SELECT * FROM problems ORDER BY problem_id")
    users = query_db("SELECT user_id,username,email,role,created_at FROM users ORDER BY user_id")
    subs = query_db("""SELECT s.sub_id,s.verdict,s.submitted_at,u.username,p.title
        FROM submissions s JOIN users u ON s.user_id=u.user_id
        JOIN problems p ON s.problem_id=p.problem_id ORDER BY s.submitted_at DESC LIMIT 50""")
    return render_template('admin.html', problems=probs, users=users, submissions=subs)

@app.route('/admin/problems/new', methods=['GET','POST'])
@admin_required
def admin_add_problem():
    if request.method == 'POST':
        pid = query_db(
            """INSERT INTO problems (title,statement,input_format,output_format,constraints_text,
               difficulty,time_limit_ms,memory_limit_kb,created_by) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
            (request.form['title'], request.form['statement'],
             request.form.get('input_format',''), request.form.get('output_format',''),
             request.form.get('constraints_text',''), request.form['difficulty'],
             int(request.form.get('time_limit_ms',1000)),
             int(request.form.get('memory_limit_kb',262144)), g.user['user_id']), commit=True)
        tc_in = request.form.getlist('tc_input')
        tc_out = request.form.getlist('tc_output')
        tc_samp = request.form.getlist('tc_sample')
        for i in range(len(tc_in)):
            query_db("INSERT INTO test_cases (problem_id,input_data,expected_output,is_sample) VALUES (%s,%s,%s,%s)",
                     (pid, tc_in[i], tc_out[i], str(i) in tc_samp), commit=True)
        flash(f'Problem #{pid} created!','success')
        return redirect(url_for('admin_panel'))
    return render_template('admin_problem.html')

@app.route('/admin/problems/<int:pid>/delete', methods=['POST'])
@admin_required
def admin_delete_problem(pid):
    query_db("DELETE FROM problems WHERE problem_id=%s",(pid,),commit=True)
    flash('Problem deleted.','info')
    return redirect(url_for('admin_panel'))

@app.route('/api/submit', methods=['POST'])
@login_required
def api_submit():
    problem_id = request.form.get('problem_id',type=int)
    code = request.form.get('code','')
    language = request.form.get('language','cpp')
    if not problem_id or not code.strip():
        return jsonify({'error':'Problem ID and code required'}), 400
    problem = query_db("SELECT * FROM problems WHERE problem_id=%s",(problem_id,),one=True)
    if not problem: return jsonify({'error':'Problem not found'}), 404
    tcs = query_db("SELECT * FROM test_cases WHERE problem_id=%s ORDER BY tc_id",(problem_id,))
    if not tcs: return jsonify({'error':'No test cases'}), 500

    work_dir = tempfile.mkdtemp(prefix='oj_')
    test_dir = os.path.join(work_dir, 'tests')
    os.makedirs(test_dir)

    try:
        ext_map = {'cpp':'.cpp','java':'.java','python':'.py'}
        src = os.path.join(work_dir, 'solution' + ext_map.get(language,'.cpp'))
        with open(src,'w') as f: f.write(code)
        for i, tc in enumerate(tcs):
            with open(os.path.join(test_dir,f'{i+1}.in'),'w') as f: f.write(tc['input_data'])
            with open(os.path.join(test_dir,f'{i+1}.out'),'w') as f: f.write(tc['expected_output'])
        judge_bin = os.path.abspath(Config.JUDGE_BINARY)
        cmd = [judge_bin, src, test_dir, str(problem['time_limit_ms']),
               str(problem['memory_limit_kb']), language]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        try: result = json.loads(proc.stdout)
        except: result = {'verdict':'IE','runtime_ms':0,'memory_kb':0,'compile_error':proc.stdout[:500],'test_results':[]}
    except subprocess.TimeoutExpired:
        result = {'verdict':'TLE','runtime_ms':0,'memory_kb':0,'compile_error':'','test_results':[]}
    except Exception as e:
        result = {'verdict':'IE','runtime_ms':0,'memory_kb':0,'compile_error':str(e),'test_results':[]}
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)

    sub_id = query_db(
        """INSERT INTO submissions (user_id,problem_id,language,code,verdict,runtime_ms,memory_kb,compile_error)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
        (g.user['user_id'], problem_id, language, code, result['verdict'],
         result.get('runtime_ms',0), result.get('memory_kb',0),
         result.get('compile_error','')), commit=True)
    if result['verdict'] == 'AC':
        already = query_db("SELECT sub_id FROM submissions WHERE user_id=%s AND problem_id=%s AND verdict='AC' AND sub_id!=%s LIMIT 1",
                           (g.user['user_id'], problem_id, sub_id), one=True)
        if not already:
            query_db("UPDATE users SET problems_solved=problems_solved+1, coins=coins+10 WHERE user_id=%s",(g.user['user_id'],),commit=True)
        
        active_b = query_db("""SELECT b.battle_id FROM battles b 
            JOIN battle_participants bp ON b.battle_id=bp.battle_id 
            WHERE bp.user_id=%s AND b.problem_id=%s AND b.status='in_progress'""",
            (g.user['user_id'], problem_id), one=True)
        if active_b:
            query_db("UPDATE battles SET status='finished', winner_id=%s WHERE battle_id=%s", (g.user['user_id'], active_b['battle_id']), commit=True)
            query_db("UPDATE users SET coins=coins+25 WHERE user_id=%s", (g.user['user_id'],), commit=True)
    result['sub_id'] = sub_id
    return jsonify(result)

@app.route('/api/problems')
def api_problems():
    return jsonify(query_db("SELECT problem_id,title,difficulty,time_limit_ms FROM problems WHERE is_public=TRUE ORDER BY problem_id"))

@app.route('/api/problems/<int:pid>')
def api_problem_detail(pid):
    p = query_db("SELECT * FROM problems WHERE problem_id=%s",(pid,),one=True)
    if not p: return jsonify({'error':'Not found'}),404
    p['samples'] = query_db("SELECT input_data,expected_output FROM test_cases WHERE problem_id=%s AND is_sample=TRUE",(pid,))
    return jsonify(p)

@app.route('/api/leaderboard')
def api_leaderboard():
    return jsonify(query_db("""SELECT u.username,u.problems_solved,u.coins,COUNT(s.sub_id) as total_submissions
        FROM users u LEFT JOIN submissions s ON u.user_id=s.user_id WHERE u.role='user'
        GROUP BY u.user_id ORDER BY u.problems_solved DESC LIMIT 100"""))

@app.route('/profile')
@login_required
def profile():
    stats = query_db("""SELECT problems_solved, coins,
        (SELECT COUNT(*) FROM submissions WHERE user_id=%s) as total_submissions
        FROM users WHERE user_id=%s""", (g.user['user_id'], g.user['user_id']), one=True)
    recent_subs = query_db("""SELECT s.*,p.title as problem_title FROM submissions s
        JOIN problems p ON s.problem_id=p.problem_id WHERE s.user_id=%s
        ORDER BY s.submitted_at DESC LIMIT 10""",(g.user['user_id'],))
    return render_template('profile.html', stats=stats, recent_subs=recent_subs)

@app.route('/sde-sheet')
def sde_sheet():
    sheets = query_db("SELECT * FROM dsa_sheets")
    if not sheets:
        return render_template('sde_sheet.html', sheets=[], topics={})
    sheet_id = sheets[0]['sheet_id']
    
    uid = g.user['user_id'] if getattr(g, 'user', None) else -1
    
    problems = query_db("""SELECT dsp.topic, p.problem_id, p.title, p.difficulty,
        (SELECT COUNT(*) FROM submissions s WHERE s.problem_id=p.problem_id AND s.verdict='AC' AND s.user_id=%s) as solved
        FROM dsa_sheet_problems dsp
        JOIN problems p ON dsp.problem_id=p.problem_id
        WHERE dsp.sheet_id=%s ORDER BY dsp.sort_order""", (uid, sheet_id))
    
    topics = {}
    for p in problems:
        t = p['topic']
        if t not in topics: topics[t] = []
        topics[t].append(p)
        
    return render_template('sde_sheet.html', sheets=sheets, topics=topics)

@app.route('/dsa-patterns')
def dsa_patterns():
    patterns = {
        "Array": {
            "Two Pointer": ["Opposite ends (left + right)", "Same direction (fast & slow pointers)", "Partition / Dutch flag"],
            "Sliding Window": {
                "Fixed Size": [],
                "Variable Size": ["Expand-Shrink", "Monotonic Window"]
            },
            "Prefix Based": ["Prefix Sum", "Prefix XOR", "2D Prefix"],
            "Kadane's / Subarray": ["Max subarray sum (Kadane's)", "Max product subarray", "Subarray with given XOR / sum"],
            "Binary Search": ["on index", "on answer"]
        },
        "String": {
            "Sliding Window": ["Longest substring without repeat", "Minimum window substring", "Anagram / permutation in string"],
            "Two Pointers": ["Palindrome check", "Reverse words / characters", "String compression"],
            "Pattern Matching": ["KMP (failure function)", "Rabin-Karp (rolling hash)", "Z-algorithm"]
        },
        "Hash map": ["Frequency Based", "Lookup Based", "Set Based", "Index Mapping", "Grouping Pattern"],
        "Stack": {
            "Monotonic Stack": ["Increasing", "Decreasing"],
            "Nearest Element": ["Next Greater", "Next Smaller", "Previous Variants"],
            "Range / Span": [],
            "min/Max Stack": [],
            "Expression Handling": [],
            "Histogram Pattern": []
        },
        "QUEUE / DEQUE": ["FIFO Processing", "Level-wise Processing", "Circular Queue Pattern", "Deque Based"],
        "LINKED LIST": ["Pointer Techniques", "Reversal", "Merge Lists"],
        "TREES": {
            "Traversal": ["DFS (Pre / In / Post order)", "BFS (Level Order / zigzag / right side view)"],
            "Recursion Patterns": ["Top Down approach", "Bottom Up approach"],
            "Path Based": ["Max path sum", "Diameter/Height / depth"],
            "BST (Binary Search Tree)": []
        },
        "Recursion": {
            "BACKTRACKING": {
                "Exploration": ["Decision Tree", "Choose-Explore-Unchoose", "Subsets (power set)", "PermutationsCombinations (nCr)", "Word search on grid", "Palindrome partitioning"],
                "Pruning / State Tracking": []
            },
            "Divide & Conquer": ["Merge sort pattern", "Quick select (Kth largest)", "Count inversions"]
        },
        "Heap": {
            "Top K/ Kth Element/ k closest points": [],
            "Greedy+ Heap": ["Task scheduler", "Meeting rooms", "Reorganize string", "Huffman encoding"],
            "K-way Merge": []
        },
        "GRAPHS": {
            "Traversal": ["BFS", "DFS"],
            "Cycle Detection": ["Directed", "Undirected"],
            "Topological Sort": ["Topological Sort (BFS / DFS)", "Kahn's algorithm (BFS in-degree)", "DFS-based topo sort"],
            "Shortest Path": ["Dijkstra", "Bellman-Ford", "Floyd-Warshall (all pairs)"],
            "Spanning Tree": ["Kruskal", "Prims"],
            "Union-Find (DSU) Detect cycle in undirected": [],
            "Bipartite/ Multi-source BFS/ 0-1 BFS": []
        },
        "TRIE": {
            "Prefix Based": ["Insert/Search", "Prefix Match"],
            "Bitwise Trie": []
        },
        "DYNAMIC PROGRAMMING": {
            "Core": ["1D", "2D"],
            "Transition Type": ["Linear DP", "Grid DP", "Decision DP"],
            "Pattern Types": ["Knapsack", "Sequence DP", "Partition DP", "Interval DP"],
            "Advanced": ["Bitmask DP", "Digit DP", "DP on Trees"],
            "Optimization": ["Memoization", "Tabulation"]
        },
        "GREEDY": {
            "Interval Greedy": ["Activity Selection", "Non-overlapping Intervals", "Minimum Removals"],
            "Scheduling Greedy": ["Deadline Based Scheduling", "Profit Based Selection"],
            "Resource Allocation": ["Minimum Platforms / Rooms", "Meeting Rooms"],
            "Jump Game Pattern": [],
            "Huffman / Merge Cost": []
        },
        "BIT MANIPULATION": {
            "Core": ["XOR Pattern", "Bit Masking"],
            "Usage": ["Subset via Bits", "Bit Checks", "Prefix XOR"]
        },
        "Sorting Algorithms": ["Bubble Sort", "Selection Sort", "Insertion Sort", "Merge Sort", "Quick Sort", "Heap Sort", "Counting Sort", "Radix Sort", "Bucket Sort"],
        "RANGE STRUCTURES": {
            "Segment Tree": ["Range Query", "Lazy Propagation"],
            "Fenwick Tree": ["Prefix Query"]
        }
    }
    return render_template('dsa_patterns.html', patterns=patterns)

@app.route('/battle')
@login_required
def battle_index():
    return render_template('battle.html')

@app.route('/api/battle/create', methods=['POST'])
@login_required
def create_battle():
    p = query_db("SELECT problem_id FROM problems ORDER BY RAND() LIMIT 1", one=True)
    if not p: return jsonify({'error':'No problems available'}), 400
    
    bid = query_db("INSERT INTO battles (problem_id, status) VALUES (%s, 'waiting')", (p['problem_id'],), commit=True)
    query_db("INSERT INTO battle_participants (battle_id, user_id) VALUES (%s, %s)", (bid, g.user['user_id']), commit=True)
    return jsonify({'battle_id': bid})

@app.route('/api/battle/join', methods=['POST'])
@login_required
def join_battle():
    bid = request.form.get('battle_id')
    b = query_db("SELECT * FROM battles WHERE battle_id=%s AND status='waiting'", (bid,), one=True)
    if not b: return jsonify({'error':'Battle not found or already started'}), 404
    
    exists = query_db("SELECT * FROM battle_participants WHERE battle_id=%s AND user_id=%s", (bid, g.user['user_id']), one=True)
    if not exists:
        query_db("INSERT INTO battle_participants (battle_id, user_id) VALUES (%s, %s)", (bid, g.user['user_id']), commit=True)
        query_db("UPDATE battles SET status='in_progress' WHERE battle_id=%s", (bid,), commit=True)
    return jsonify({'success': True, 'problem_id': b['problem_id']})

@app.route('/api/battle/simulate/<int:bid>', methods=['POST'])
@login_required
def simulate_battle(bid):
    b = query_db("SELECT * FROM battles WHERE battle_id=%s AND status='waiting'", (bid,), one=True)
    if not b: return jsonify({'error':'Battle not found or already started'}), 404
    
    bot_id = 999999
    bot = query_db("SELECT * FROM users WHERE user_id=%s", (bot_id,), one=True)
    if not bot:
        query_db("INSERT INTO users (user_id, username, email, password_hash) VALUES (%s, 'BattleBot', 'bot@bot.com', 'bot')", (bot_id,), commit=True)
    
    query_db("INSERT INTO battle_participants (battle_id, user_id) VALUES (%s, %s)", (bid, bot_id), commit=True)
    query_db("UPDATE battles SET status='in_progress' WHERE battle_id=%s", (bid,), commit=True)
    return jsonify({'success': True})

@app.route('/api/battle/status/<int:bid>')
def battle_status(bid):
    b = query_db("SELECT * FROM battles WHERE battle_id=%s", (bid,), one=True)
    if not b: return jsonify({'error':'Not found'}), 404
    participants = query_db("SELECT u.username, u.user_id FROM battle_participants bp JOIN users u ON bp.user_id=u.user_id WHERE bp.battle_id=%s", (bid,))
    return jsonify({'status': b['status'], 'winner_id': b['winner_id'], 'participants': participants, 'problem_id': b['problem_id']})

@app.route('/company-wise')
def company_wise():
    user = get_current_user()
    companies = query_db("SELECT * FROM companies ORDER BY name ASC")
    
    solved_counts = {}
    if user:
        counts = query_db("""
            SELECT cp.company_id, COUNT(DISTINCT s.problem_id) as solved 
            FROM submissions s 
            JOIN company_problems cp ON s.problem_id = cp.problem_id 
            WHERE s.user_id = %s AND s.verdict = 'AC' 
            GROUP BY cp.company_id
        """, (user['user_id'],))
        for c in counts:
            solved_counts[c['company_id']] = c['solved']
            
    for comp in companies:
        comp['solved'] = solved_counts.get(comp['company_id'], 0)
        
    return render_template('company_wise.html', companies=companies)

@app.route('/company-wise/<name>')
def company_detail(name):
    user = get_current_user()
    comp = query_db("SELECT * FROM companies WHERE LOWER(name)=%s", (name.lower(),), one=True)
    if not comp: return "Company not found", 404
    
    problems = query_db("""
        SELECT p.problem_id, p.title, p.difficulty, cp.frequency_score
        FROM company_problems cp
        JOIN problems p ON cp.problem_id = p.problem_id
        WHERE cp.company_id = %s
        ORDER BY cp.frequency_score DESC, p.problem_id ASC
    """, (comp['company_id'],))
    
    solved_set = set()
    if user:
        solved = query_db("""
            SELECT DISTINCT problem_id FROM submissions 
            WHERE user_id=%s AND verdict='AC'
        """, (user['user_id'],))
        solved_set = set(s['problem_id'] for s in solved)
        
    all_topics = ['Array', 'String', 'Hash Table', 'Dynamic Programming', 'Math', 'Sorting', 'Greedy', 'Depth-First Search', 'Binary Search', 'Matrix', 'Tree', 'Breadth-First Search', 'Bit Manipulation', 'Two Pointers', 'Prefix Sum']
    
    for p in problems:
        idx1 = (p['problem_id'] * 7) % len(all_topics)
        idx2 = (p['problem_id'] * 13) % len(all_topics)
        
        p['topics'] = [all_topics[idx1]]
        if idx1 != idx2 and (p['problem_id'] % 2 == 0):
            p['topics'].append(all_topics[idx2])
            
        p['extra_topics'] = (p['problem_id'] % 3) + 1 if (p['problem_id'] % 4 == 0) else 0

    # Stats
    easy_count = sum(1 for p in problems if p['difficulty'].lower() == 'easy')
    medium_count = sum(1 for p in problems if p['difficulty'].lower() == 'medium')
    hard_count = sum(1 for p in problems if p['difficulty'].lower() == 'hard')
    
    return render_template('company_detail.html', 
                           company=comp, 
                           problems=problems,
                           solved_set=solved_set,
                           easy_count=easy_count,
                           medium_count=medium_count,
                           hard_count=hard_count)

@app.route('/playground')
def playground():
    return render_template('playground.html')

@app.route('/api/playground/run', methods=['POST'])
def api_playground_run():
    code = request.form.get('code', '')
    language = request.form.get('language', 'cpp')
    custom_input = request.form.get('custom_input', '')
    
    if not code.strip():
        return jsonify({'output': 'Error: No code provided'})

    work_dir = tempfile.mkdtemp(prefix='play_')
    
    try:
        ext_map = {'cpp': '.cpp', 'java': '.java', 'python': '.py'}
        src = os.path.join(work_dir, 'solution' + ext_map.get(language, '.cpp'))
        with open(src, 'w') as f:
            f.write(code)
            
        executable = os.path.join(work_dir, 'a.out')
        output_str = ""
        
        if language == 'cpp':
            # Compile C++
            cmp_proc = subprocess.run(['g++', '-O2', '-std=c++17', src, '-o', executable], capture_output=True, text=True)
            if cmp_proc.returncode != 0:
                return jsonify({'output': 'Compile Error:\n' + cmp_proc.stderr})
            run_cmd = [executable]
        elif language == 'java':
            # Compile Java
            cmp_proc = subprocess.run(['javac', src], capture_output=True, text=True)
            if cmp_proc.returncode != 0:
                return jsonify({'output': 'Compile Error:\n' + cmp_proc.stderr})
            run_cmd = ['java', '-cp', work_dir, 'Solution'] # Assumes class Solution
        elif language == 'python':
            run_cmd = ['python3', src]
            
        # Run the code
        run_proc = subprocess.run(run_cmd, input=custom_input, capture_output=True, text=True, timeout=5)
        output_str = run_proc.stdout
        if run_proc.stderr:
            output_str += "\n[Error Output]\n" + run_proc.stderr
            
    except subprocess.TimeoutExpired:
        return jsonify({'output': 'Time Limit Exceeded (5s)'})
    except Exception as e:
        return jsonify({'output': 'Internal Error: ' + str(e)})
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
        
    return jsonify({'output': output_str})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
