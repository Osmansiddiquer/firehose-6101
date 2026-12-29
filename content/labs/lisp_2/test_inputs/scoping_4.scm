(define (starting-with money) (lambda (rent food) (- money rent food)))  ; => something
(define money 50)  ; => 50
(define wallet (starting-with 900))  ; => something
(wallet 500 120)  ; => 280
((starting-with 30) 1 2)  ; => 27
money  ; => 50
rent  ; => SchemeNameError
food  ; => SchemeNameError
