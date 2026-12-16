import numpy as np
TOL=1e-7

def adaptive_observed(l,u,mask,mu,observed_sum,reveal):
    """Policy receives only bounds, calibration predictions, observed sum and a query callback."""
    L=observed_sum+l[mask].sum(); H=observed_sum+u[mask].sum()
    left=list(range(len(mask))); order=[]
    while left:
        j=mask[left]
        v=u[j]-l[j] if H<-TOL or L>TOL else np.maximum((u[j]-mu[j])/max(H,TOL),(mu[j]-l[j])/max(-L,TOL))
        k=left.pop(int(np.argmax(v))); i=mask[k]; order.append(k)
        value=reveal(i)
        L+=value-l[i]; H-=u[i]-value
    return np.array(order)

def adaptive(actual,l,u,mask,mu):
    observed=np.ones(len(actual),dtype=bool); observed[mask]=False
    return adaptive_observed(l,u,mask,mu,actual[observed].sum(),lambda i: actual[i])
