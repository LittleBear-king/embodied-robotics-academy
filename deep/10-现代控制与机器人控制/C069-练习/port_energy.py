"""Virtual mass-spring port ledger and discrete negative witnesses."""
import sys
import unittest


def energy(xv,m,k):
    x,v=xv
    return .5*(m*v*v+k*x*x)


def midpoint(xv,f,dt,m,b,k):
    x,v=xv
    vm=(m*v+.5*dt*(f-k*x))/(m+.5*dt*b+.25*dt*dt*k)
    return (x+dt*vm,2*vm-v)


def explicit(xv,f,dt,m,b,k):
    x,v=xv
    return (x+dt*v,v+dt*(f-b*v-k*x)/m)


def ledger(prev,nxt,f,dt,m,b,k):
    vm=(prev[1]+nxt[1])/2
    work=dt*f*vm
    loss=dt*b*vm*vm
    delta=energy(nxt,m,k)-energy(prev,m,k)
    return delta,work,loss,delta-work+loss


class Evidence(unittest.TestCase):
    def test_midpoint_independent_hand_step(self):
        state=(1.,0.)
        nxt=midpoint(state,0.,.2,1.,0.,4.)
        self.assertAlmostEqual(nxt[0],12/13)
        self.assertAlmostEqual(nxt[1],-10/13)
        self.assertAlmostEqual(energy(nxt,1.,4.),2.)
        self.assertAlmostEqual(ledger(state,nxt,0.,.2,1.,0.,4.)[3],0.)

    def test_zero_port_work_explicit_creates_energy(self):
        prev=(1.,0.)
        nxt=explicit(prev,0.,.2,1.,0.,4.)
        self.assertEqual(nxt,(1.,-.8))
        delta,work,loss,res=ledger(prev,nxt,0.,.2,1.,0.,4.)
        self.assertAlmostEqual(delta,.32)
        self.assertEqual(work,0.)
        self.assertEqual(loss,0.)
        self.assertAlmostEqual(res,.32)

    def test_variable_effort_exact_midpoint_dissipation_ledger(self):
        xv=(.4,-.6)
        total=0.
        stored0=energy(xv,1.3,5.)
        for f in (2.,-3.,.8,.0,1.4):
            nxt=midpoint(xv,f,.17,1.3,.8,5.)
            _,w,d,r=ledger(xv,nxt,f,.17,1.3,.8,5.)
            self.assertAlmostEqual(r,0.)
            self.assertGreaterEqual(d,0.)
            total+=w-d
            xv=nxt
        self.assertAlmostEqual(energy(xv,1.3,5.)-stored0,total)

    def test_coupled_passive_wall_port_cancels_pointwise(self):
        initial=(.4,-.3)
        m,b,k,ke,dt=1.2,.5,2.,9.,.08
        xv=initial
        for _ in range(20):
            nxt=midpoint(xv,0.,dt,m,b,k+ke)
            fe=-ke*(xv[0]+nxt[0])/2
            delta,work,loss,r=ledger(xv,nxt,fe,dt,m,b,k)
            wall_delta=.5*ke*(nxt[0]**2-xv[0]**2)
            self.assertAlmostEqual(work,-wall_delta)
            self.assertAlmostEqual(r,0.)
            self.assertAlmostEqual(delta+wall_delta,-loss)
            xv=nxt

    def test_moving_spring_reference_is_second_energy_port(self):
        k,x,old_ref,new_ref=4.,0.,0.,.3
        delta=.5*k*((x-new_ref)**2-(x-old_ref)**2)
        torque_on_ref=-k*((old_ref+new_ref)/2-x)
        self.assertAlmostEqual(delta,.18)
        self.assertAlmostEqual(delta,-torque_on_ref*(new_ref-old_ref))
        self.assertEqual(x-x,0.)


if __name__=="__main__":
    if sys.argv[1:]==["--demo"]:
        m,b,k,dt=1.,0.,4.,.2
        for alg in (midpoint,explicit):
            xv=(1.,0.)
            nxt=alg(xv,0.,dt,m,b,k)
            print(alg.__name__,"state",nxt,"delta, work, loss, residual",ledger(xv,nxt,0.,dt,m,b,k))
    else:
        unittest.main()
