(begin
  (define step 10)
  (define (add-step n) (+ n step))   ; uses step from the outside
  (define step 100)
  (map add-step (list 1 2 3))
)
