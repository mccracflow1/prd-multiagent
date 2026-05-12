import { Component, computed, inject, input } from '@angular/core';
import { Router } from '@angular/router';
import { STEPPER_NODES, StepperNode } from '../../core/models/domain';

type NodeState = 'done' | 'active' | 'pending';

interface NodeViewModel extends StepperNode {
  state: NodeState;
}

@Component({
  selector: 'app-stepper',
  standalone: true,
  template: `
    <div class="stepper">
      @for (node of nodeStates(); track node.index; let i = $index) {
        @if (i > 0) {
          <div class="connector" [class.connector-lit]="nodeStates()[i - 1].state === 'done'"></div>
        }
        <div class="phase">
          <button
            class="node"
            [class.node-big]="node.big"
            [class.node-small]="!node.big"
            [class.node-done]="node.state === 'done'"
            [class.node-active]="node.state === 'active'"
            [class.node-pending]="node.state === 'pending'"
            [class.node-pulse]="node.state === 'active' && node.big"
            [disabled]="node.state === 'pending'"
            [attr.aria-label]="node.label + ' (' + node.state + ')'"
            (click)="onNodeClick(node)"
          >@if (node.state === 'done' && node.big) { ✓ }</button>
          <span
            class="phase-label"
            [class.label-small]="!node.big"
            [class.lbl-done]="node.state === 'done'"
            [class.lbl-active]="node.state === 'active'"
            [class.lbl-pending]="node.state === 'pending'"
          >{{ node.label }}</span>
        </div>
      }
    </div>
  `,
  styles: [`
    .stepper {
      display: flex;
      align-items: flex-start;
      background: var(--bg-bc);
      border-bottom: 1px solid var(--bdr-sub);
      padding: 10px 16px 8px;
      flex-shrink: 0;
      transition: background 0.25s;
    }

    .phase {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 4px;
      flex-shrink: 0;
    }

    /* connector line between nodes */
    .connector {
      flex: 1;
      height: 1px;
      background: var(--tx-faint);
      opacity: 0.35;
      min-width: 6px;
      margin-top: 12px; /* half of 24px big circle — aligns connector to circle centres */
    }
    .connector-lit {
      background: var(--tag-blue-txt);
      opacity: 0.45;
    }

    /* shared node base */
    .node {
      border-radius: 50%;
      border: 1.5px solid;
      display: flex;
      align-items: center;
      justify-content: center;
      font-weight: 700;
      padding: 0;
      transition: border-color 0.2s, color 0.2s, background 0.2s;
    }

    /* big circle (phase entry): 24px, centre at 12px from top → matches connector */
    .node-big {
      width: 24px;
      height: 24px;
      font-size: 11px;
    }

    /* small circle (sub-state): 14px + margin-top:5px → centre at 12px from top */
    .node-small {
      width: 14px;
      height: 14px;
      font-size: 8px;
      margin-top: 5px;
    }

    /* state colours */
    .node-done {
      border-color: var(--tx-faint);
      background: transparent;
      color: var(--tx-faint);
      cursor: pointer;
    }
    .node-done:hover:not(:disabled) {
      border-color: var(--tx-2nd);
      color: var(--tx-2nd);
    }

    .node-active {
      border-color: var(--tag-blue-txt);
      background: var(--tag-blue-bg);
      color: var(--tag-blue-txt);
      cursor: pointer;
    }

    /* pulse only on big active nodes */
    .node-pulse {
      animation: stepper-pulse 1.6s ease-out infinite;
    }

    .node-pending {
      border-color: var(--tx-faint);
      background: transparent;
      color: var(--tx-faint);
      opacity: 0.35;
      cursor: default;
    }

    @keyframes stepper-pulse {
      0%   { box-shadow: 0 0 0 0   rgba(147, 197, 253, 0.45); }
      70%  { box-shadow: 0 0 0 6px rgba(147, 197, 253, 0);    }
      100% { box-shadow: 0 0 0 0   rgba(147, 197, 253, 0);    }
    }

    /* labels below circles */
    .phase-label {
      font-size: 10px;
      white-space: nowrap;
      font-family: 'Inter', sans-serif;
    }
    .label-small { font-size: 8px; }
    .lbl-done    { color: var(--tx-faint); }
    .lbl-active  { color: var(--tag-blue-txt); font-weight: 600; }
    .lbl-pending { color: var(--tx-faint); opacity: 0.4; }
  `],
})
export class StepperComponent {
  featureId         = input.required<string>();
  currentStateIndex = input.required<number>();

  private router = inject(Router);

  nodeStates = computed<NodeViewModel[]>(() => {
    const idx = this.currentStateIndex();
    return STEPPER_NODES.map(n => ({
      ...n,
      state: idx > n.index ? 'done'
           : idx === n.index ? 'active'
           : 'pending',
    }));
  });

  onNodeClick(node: NodeViewModel): void {
    if (node.state === 'pending') return;
    if (node.state === 'done') {
      this.router.navigate([node.route, this.featureId()], { queryParams: { historial: 'true' } });
    } else {
      // active — navigate without historial to strip it (useful from historial mode)
      this.router.navigate([node.route, this.featureId()]);
    }
  }
}
