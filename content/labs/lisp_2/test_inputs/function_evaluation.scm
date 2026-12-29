(define (say f) (define last f))  ; => something
((say +) 3 4)  ; => 7
last  ; => SchemeNameError
(((lambda (f) (lambda (a) (f a a))) *) 9)  ; => 81
((define minus -) 9 4)  ; => 5
(minus 9 5)  ; => 4
(((lambda () (lambda () 12))))  ; => 12
