#!/usr/bin/env python3
"""mini_lisp - Minimal Lisp with macros and quasiquote."""
import sys, argparse, math

class Symbol(str): pass
class Env(dict):
    def __init__(self, params=(), args=(), outer=None):
        self.update(zip(params, args)); self.outer = outer
    def find(self, s):
        if s in self: return self
        if self.outer: return self.outer.find(s)
        raise NameError(f"Undefined: {s}")

def tokenize(s):
    s = s.replace("(", " ( ").replace(")", " ) ").replace("`"," ` ").replace(",@"," ,@ ").replace(","," , ")
    return s.split()

def atom(token):
    try: return int(token)
    except ValueError:
        try: return float(token)
        except ValueError: return Symbol(token)

def read_from(tokens):
    if not tokens: raise SyntaxError("EOF")
    t = tokens.pop(0)
    if t == "(":
        L = []
        while tokens[0] != ")": L.append(read_from(tokens))
        tokens.pop(0); return L
    if t == ")": raise SyntaxError("Unexpected )")
    if t == "'": return [Symbol("quote"), read_from(tokens)]
    if t == "`": return [Symbol("quasiquote"), read_from(tokens)]
    if t == ",": return [Symbol("unquote"), read_from(tokens)]
    if t == ",@": return [Symbol("unquote-splicing"), read_from(tokens)]
    return atom(t)

def parse(s): return read_from(tokenize(s))

def std_env():
    e = Env()
    import operator as op
    e.update({"+":op.add,"-":op.sub,"*":op.mul,"/":op.truediv,
        "=":op.eq,"<":op.lt,">":op.gt,"<=":op.le,">=":op.ge,
        "car":lambda x:x[0],"cdr":lambda x:x[1:],"cons":lambda x,y:[x]+(list(y) if isinstance(y,list) else [y]),
        "list":lambda *x:list(x),"null?":lambda x:x==[],"len":len,
        "append":lambda *x:sum((list(a) for a in x),[]),
        "map":lambda f,l:list(map(f,l)),"filter":lambda f,l:list(filter(f,l)),
        "reduce":lambda f,l,i:__import__("functools").reduce(f,l,i),
        "print":lambda *x:print(*x),"not":lambda x:not x,
        "and":lambda a,b:a and b,"or":lambda a,b:a or b,
        "#t":True,"#f":False,"nil":[],"pi":math.pi,"sqrt":math.sqrt})
    return e

def eval_(x, env):
    while True:
        if isinstance(x, Symbol): return env.find(x)[x]
        if not isinstance(x, list): return x
        if not x: return []
        op = x[0]
        if op == "quote": return x[1]
        if op == "quasiquote": return qq_expand(x[1], env)
        if op == "define":
            if isinstance(x[1], list):
                env[x[1][0]] = Lambda(x[1][1:], x[2], env); return None
            env[x[1]] = eval_(x[2], env); return None
        if op == "defmacro":
            env[x[1]] = Macro(x[2], x[3], env); return None
        if op == "lambda": return Lambda(x[1], x[2], env)
        if op == "if":
            x = x[2] if eval_(x[1], env) else (x[3] if len(x)>3 else None); continue
        if op == "begin":
            for s in x[1:-1]: eval_(s, env)
            x = x[-1]; continue
        if op == "set!": env.find(x[1])[x[1]] = eval_(x[2], env); return None
        if op == "let":
            inner = Env(outer=env)
            for b in x[1]: inner[b[0]] = eval_(b[1], env)
            env = inner; x = x[2]; continue
        proc = eval_(x[0], env)
        if isinstance(proc, Macro):
            expanded = proc.expand(x[1:])
            x = expanded; continue
        args = [eval_(a, env) for a in x[1:]]
        if isinstance(proc, Lambda):
            env = Env(proc.params, args, proc.env); x = proc.body; continue
        return proc(*args)

def qq_expand(x, env):
    if not isinstance(x, list): return x
    if x and x[0] == Symbol("unquote"): return eval_(x[1], env)
    result = []
    for item in x:
        if isinstance(item, list) and item and item[0] == Symbol("unquote-splicing"):
            result.extend(eval_(item[1], env))
        else: result.append(qq_expand(item, env))
    return result

class Lambda:
    def __init__(self, params, body, env): self.params=params; self.body=body; self.env=env
    def __call__(self, *args): return eval_(self.body, Env(self.params, args, self.env))

class Macro:
    def __init__(self, params, body, env): self.params=params; self.body=body; self.env=env
    def expand(self, args):
        local = Env(self.params, args, self.env)
        return eval_(self.body, local)

def run(code, env=None):
    if env is None: env = std_env()
    tokens = tokenize(f"(begin {code})")
    return eval_(read_from(tokens), env)

def main():
    p = argparse.ArgumentParser(description="Mini Lisp")
    p.add_argument("--demo", action="store_true")
    args = p.parse_args()
    if args.demo:
        env = std_env()
        run("""
(define (factorial n) (if (<= n 1) 1 (* n (factorial (- n 1)))))
(print "10! =" (factorial 10))
(define (fib n) (if (<= n 1) n (+ (fib (- n 1)) (fib (- n 2)))))
(print "fib(15) =" (fib 15))
(print "squares:" (map (lambda (x) (* x x)) (list 1 2 3 4 5)))
(define (compose f g) (lambda (x) (f (g x))))
(define inc (lambda (x) (+ x 1)))
(define dbl (lambda (x) (* x 2)))
(print "inc(dbl(5)) =" ((compose inc dbl) 5))
""", env)
    else:
        env = std_env()
        while True:
            try:
                line = input("lisp> "); r = run(line, env)
                if r is not None: print(r)
            except EOFError: break
            except Exception as e: print(f"Error: {e}")
if __name__ == "__main__": main()
