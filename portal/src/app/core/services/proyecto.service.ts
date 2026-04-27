import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { Proyecto, ProyectoCreate } from '../models/domain';

@Injectable({ providedIn: 'root' })
export class ProyectoService {
  private readonly base = `${environment.apiUrl}/proyectos`;

  constructor(private http: HttpClient) {}

  listar(propietarioId?: string, skip = 0, limit = 100): Observable<Proyecto[]> {
    let params = new HttpParams().set('skip', skip).set('limit', limit);
    if (propietarioId) params = params.set('propietario_id', propietarioId);
    return this.http.get<Proyecto[]>(`${this.base}/`, { params });
  }

  obtener(id: string): Observable<Proyecto> {
    return this.http.get<Proyecto>(`${this.base}/${id}`);
  }

  crear(data: ProyectoCreate): Observable<Proyecto> {
    return this.http.post<Proyecto>(`${this.base}/`, data);
  }
}
