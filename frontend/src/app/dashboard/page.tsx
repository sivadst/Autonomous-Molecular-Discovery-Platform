'use client';

import { useEffect, useState } from 'react';
import { useRouter } from 'next/navigation';
import { useQuery } from '@tanstack/react-query';
import { useAuthStore } from '@/store/authStore';
import { fetchApi } from '@/lib/api';
import { SmilesRenderer } from '@/components/dashboard/SmilesRenderer';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table';

export default function Dashboard() {
  const router = useRouter();
  const { token, user, logout } = useAuthStore();
  const [activeLoopId, setActiveLoopId] = useState<number | null>(1); // Assuming 1 for demo

  useEffect(() => {
    if (!token) {
      router.push('/login');
    }
  }, [token, router]);

  const { data: loopStatus } = useQuery({
    queryKey: ['loopStatus', activeLoopId],
    queryFn: () => fetchApi(`/loops/${activeLoopId}/status`),
    refetchInterval: 2000,
    enabled: !!token && !!activeLoopId,
  });

  const { data: loopResults } = useQuery({
    queryKey: ['loopResults', activeLoopId],
    queryFn: () => fetchApi(`/loops/${activeLoopId}/results`),
    refetchInterval: 5000,
    enabled: !!token && !!activeLoopId,
  });

  const { data: experiments } = useQuery({
    queryKey: ['experiments'],
    queryFn: () => fetchApi('/experiments/'),
    refetchInterval: 2000,
    enabled: !!token,
  });

  const startCampaign = async () => {
    try {
      const res = await fetchApi('/loops/start', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          project_id: 1,
          target_properties: { logS: 'maximize' },
          max_cycles: 5
        })
      });
      setActiveLoopId(res.id);
    } catch (e) {
      console.error(e);
    }
  };

  if (!token) return null;

  return (
    <div className="min-h-screen p-8 bg-gray-50 dark:bg-gray-900 text-gray-900 dark:text-gray-100">
      <div className="max-w-7xl mx-auto space-y-8">
        <div className="flex justify-between items-center">
          <h1 className="text-3xl font-bold">AutoLab Dashboard</h1>
          <div className="flex items-center space-x-4">
            <span>{(user as any)?.email}</span>
            <Button variant="outline" onClick={logout}>Logout</Button>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <Card>
            <CardHeader>
              <CardTitle>Discovery Loop Status</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                <p>Status: <span className="font-semibold">{loopStatus?.status || 'Idle'}</span></p>
                <p>Cycle: <span className="font-semibold">{loopStatus?.cycle_number || 0}</span></p>
                <p>Best Score: <span className="font-semibold">{loopStatus?.best_score?.toFixed(4) || 'N/A'}</span></p>
                <Button className="w-full mt-4" onClick={startCampaign} disabled={loopStatus?.status === 'running'}>
                  Launch Campaign
                </Button>
              </div>
            </CardContent>
          </Card>

          <Card className="md:col-span-2">
            <CardHeader>
              <CardTitle>Best Molecule Found</CardTitle>
            </CardHeader>
            <CardContent className="flex justify-center items-center h-48">
              {loopStatus?.best_molecule ? (
                <SmilesRenderer smiles={loopStatus.best_molecule} width={300} height={180} />
              ) : (
                <p className="text-gray-500">No molecules tested yet.</p>
              )}
            </CardContent>
          </Card>
        </div>

        <Tabs defaultValue="experiments">
          <TabsList>
            <TabsTrigger value="experiments">Recent Experiments</TabsTrigger>
            <TabsTrigger value="iterations">Loop Iterations</TabsTrigger>
          </TabsList>

          <TabsContent value="experiments">
            <Card>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>ID</TableHead>
                      <TableHead>Molecule</TableHead>
                      <TableHead>Structure</TableHead>
                      <TableHead>Status</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {experiments?.slice(0, 10).map((exp: unknown) => (
                      <TableRow key={(exp as any).id}>
                        <TableCell>{(exp as any).id}</TableCell>
                        <TableCell className="max-w-[200px] truncate">{(exp as any).molecule_smiles}</TableCell>
                        <TableCell>
                          <SmilesRenderer smiles={(exp as any).molecule_smiles} width={100} height={50} />
                        </TableCell>
                        <TableCell>{(exp as any).status}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="iterations">
             <Card>
              <CardContent className="p-0">
                <Table>
                  <TableHeader>
                    <TableRow>
                      <TableHead>Cycle</TableHead>
                      <TableHead>Molecules Tested</TableHead>
                      <TableHead>Best Score</TableHead>
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {loopResults?.iterations?.map((iter: unknown) => (
                      <TableRow key={(iter as any).cycle}>
                        <TableCell>{(iter as any).cycle}</TableCell>
                        <TableCell>{(iter as any).molecules_tested}</TableCell>
                        <TableCell>{(iter as any).best_score?.toFixed(4)}</TableCell>
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
